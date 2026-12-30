# Limitations

## 1. Experimental scope

All experiments reported so far use synthetic reference worlds with finite vocabularies and predefined rule sets.

Tesaron has not yet demonstrated general semantic discovery, natural-language understanding, or reliable inference over
real-world knowledge bases.

## 2. Closed-world reference semantics

The current reference-world generator uses a closed-world assumption over a finite vocabulary:

- True atoms are determined by the closure of generated base facts under the specified positive-head rules.
- Every in-vocabulary atom outside this closure is considered false.
- Ground-truth values are available by construction to the external evaluation process.

This assumption belongs to the benchmark's reference semantics. It does not mean that Tesaron's epistemic
representation equates unknown with false.

Belnap's four-valued interface preserves the distinction between:

- T: evidence for truth only
- F: evidence for falsity only
- B: evidence for both
- U: neither truth nor falsity is established

## 3. Supplied rules

The current experiments evaluate representation and inference under supplied rule sets. They do not establish that
Tesaron can independently discover, validate, or learn arbitrary semantic rules.

## 4. External validity

Passing synthetic-world experiments is not evidence of equivalent performance on natural language, incomplete
real-world ontologies, dynamically changing knowledge, or open-world environments.

These require separate experiments with independently constructed datasets, reference standards, and evaluation
protocols.

## 5. Design limitations recorded after the results

The sections below were written after the v0.2–v0.9 results. They draw on the blind post-run audits and on an external
review (2026-11-30). They describe the design and change no verdict.

### 5.1 Information from the reference world inside the system

- Possibilistic c-means starts from the world's true class prototypes.
- η = 2σ² uses the world's true feature noise σ.
- The decoder receives the world's true rules. v0.2 also ran a faulty twin with altered rules, as a diagnostic.
- In v0.2 and v0.3 the source support degrees are the sources' true reliabilities. In v0.5 to v0.9 the system
  learns degrees from conflicts and checks instead; they do not estimate the true reliabilities (§5.3).

With correct rules, a derivation from correct premises is correct. New false conclusions therefore mainly measure how
wrong evidence propagates through correct rules.

### 5.2 Evidence aggregation by max (author decision A-2)

The support of a relation atom is the largest support among its reports, separately for each polarity
(`tesaron/encoder/core.py`).

- Repeated reports of one source, and copies at the same degree, cannot inflate support. This was the reason for the choice.
  A further reporter with another degree can still raise the largest one, so claims with more reporters have more chances
  of a high degree.
- Independent agreement is not rewarded either: four reports at 0.65 give 0.65, below a single report at 0.90.
- Other aggregations (for example the probabilistic sum, the Łukasiewicz t-conorm, or models of source dependence) have
  not been tested. A probabilistic aggregation would also need a new meaning for the degrees, which are memberships,
  not probabilities.

### 5.3 Conflict as the only learning signal (v0.5 to v0.7)

The estimator of v0.5, unchanged in v0.6 and v0.7, lowers a source's degree only through reports that are the only report supplying their fact and
whose removal changes the set of conflicts (`SPEC_v0.5.md`, implicated report). A wrong report that never meets a conflict is not seen.

Conflicts include direct contradictions between sources, which need no rule, and a report confirmed by another source is
not blamed. The estimator therefore already uses agreement among sources in part. How much of its learning comes from
the rules was not measured in v0.5. In v0.7, switching on the rules and the class evidence together raised the measure of source ordering from 0.019 to 0.072, where the
true reliabilities reach 0.151; learned degrees did not reach the claimed half of the true reliabilities ([`REPORT_v0.7.md`](REPORT_v0.7.md)).

In v0.8, leaving out the reports that nothing checked gave ratios of 0.548 and 0.545 ([`REPORT_v0.8.md`](REPORT_v0.8.md)), in the same synthetic setting: independent report errors, no copying, and the rules, class prototypes and noise scale given.

In v0.9 two of eight sources copied a partner, outside the rule checks. The estimator that discounts agreements beyond what the rule checks explain gave 0.627 and 0.624. Descriptively, the rule checks alone gave 0.587 and 0.582, agreements counted in full with the same treatment of class facts 0.538 and 0.538, and S-14 of v0.8 0.487 and 0.484 ([`REPORT_v0.9.md`](REPORT_v0.9.md)). The study excluded copies inside the rule checks, chains and groups of copiers, and shared mistakes without copying.

- v0.4 found that only about a fifth of the wrong relation evidence ever becomes visible as a conflict.
- In v0.5 the learned ordering was above the same degrees shuffled among the sources (descriptive), but T-2 was not
  demonstrated.
- Other error signals have not been tested: agreement alone, without conflicts, an external reference, a source's past
  record, temporal consistency, richer ontological constraints. Some of them need truth labels.

### 5.4 Class evidence depends on the number of rows

- η is set for a single feature row (2σ²), but an entity's typicality is computed from the mean of its rows in
  D_derive.
- Consider an entity whose class center is fitted at its true mean, with m = 2 and α = 0.7. The chance that its own
  class atom is T with n rows is 1 − exp(−3n/7): 0.35, 0.58, 0.72, 0.82 and 0.88 for n = 1 to 5. With the default
  sampling (5 rows per entity, sampling ratio 0.8, derive fraction 0.7) this is about 0.67 overall.
- `SPEC.md` does not state this dependence as a design decision.
- A class unit's μ⁻ is always 0, since low typicality is absence of evidence. A class atom is therefore never F by
  observation, only by a rule.

### 5.5 Degenerate clustering

A fit counts as degenerate only if two fitted centers come closer than half the smallest distance between prototypes
(`tesaron/encoder/pcm.py`). A center that moves into another class's region while staying far from the other centers
passes the check, and class labels follow the order of the initial centers.

### 5.6 Abduction and the criterion

- The verdict excludes hypotheses (author decision A-6). New true conclusions, new false conclusions and uncertainty
  therefore do not depend on `k_abduction`, and abduction can only lower feasibility (v0.2 post-run audit, A1).
- From v0.3 on, T-1 is read at k = 0.
- The criterion does not measure the quality of hypotheses.
- Hypotheses for one atom can take both channels. This affects only descriptive outputs.

### 5.7 Metrics and baselines

- The criterion's axes are the shares of new true and new false conclusions in a sparse closed world. Per-class
  precision and recall, balanced accuracy, MCC and a prior-only baseline are not part of the criterion or the verdicts.
- When all encoded evidence is positive, the criterion's constraints cannot exclude the strategy "answer T
  everywhere". In v0.3 the all_true baseline scored on 22 of 30 development worlds, so G7a was narrowed to four
  baselines.
- T-1's new_false is a share whose population changes with α: an atom that gains direct evidence leaves it. The share can
  therefore rise without any new wrong conclusion (for example from 1/11 to 1/6 when five correct decisions leave), and
  it can fall without a correction. How often this happened in v0.2 and v0.3 was not measured.

### 5.8 Statistical power

Each pre-registration printed the power of its rule. In v0.5, 45 of 50 defined worlds were needed (one-sided Wilson
lower bound of 0.80). If the true per-world rate is 0.95, 0.90, 0.85 or 0.80, the chance of HOLDS is 0.96, 0.62, 0.22
or 0.048 (`prereg/PREREG_v0.5.md` §7). At this size, a NOT DEMONSTRATED verdict is weak evidence that the property is
absent.

In v0.6 the problem was not power but the hypothesis. H1 (a mean macro-AUC above 0.50) was planned for a mean of 0.556, but in these worlds a system with equal source degrees reaches 0.636, and one with
the learned degrees inverted 0.623 (post hoc). One third of the statistic is the class component, which stayed near 0.88 in every assignment examined; its evidence starts
from the true prototypes (§5.1). A supported H1 is therefore weak evidence about the learned degrees ([`REPORT_v0.6.md`](REPORT_v0.6.md) §7).

In v0.7 a system that reaches exactly the threshold of one half normally fails. The table of `prereg/PREREG_v0.7.md` §7 gives pass frequencies for one artificial family of
degrees only; it excludes no particular share after the failed test.

### 5.9 Reproducibility scope

- Byte-for-byte reproduction was verified on Windows 11 with Python 3.14.2 and NumPy 2.4.1. The runners of v0.5 and v0.6 refuse
  other versions.
- For v0.6 it was verified on the machine of the run only. Its `reproduce` command refuses any other platform, so nobody else can run it; others can check the
  published numbers from the published inputs ([`REPORT_v0.6.md`](REPORT_v0.6.md) §9). A rerun of v0.6 on Linux has not been made.
- v0.7 was repeated in full on the machine of the run. Seven of its 1,000 pairs, computed again under Ubuntu 24.04 on the same machine, gave the same values. Some of its
  descriptive AUCs depend on the last digit of the class fit ([`REPORT_v0.7.md`](REPORT_v0.7.md) §7).
- v0.8 was repeated in full on the machine of the run; six pairs gave the same bytes under Ubuntu 24.04 there. On a processor without AVX-512 the descriptive M and AUC of D can
  change; in 100 pairs tried, no quantity of a test did ([`REPORT_v0.8.md`](REPORT_v0.8.md) §7).
- v0.9 was repeated in full on the machine of the run. Seven rehearsal pairs gave the same bytes under Ubuntu 24.04 there before the freeze; the remark on M and the AUC of D holds for it too.
- A rerun of the v0.5 test step on Linux (Ubuntu 24.04, the same Python and NumPy) gave the same verdicts, counts and
  per-world outcomes, but not the same bytes ([`run/v05_linux/COMPARE.json`](run/v05_linux/COMPARE.json)):
  - the class typicalities, and the statement degrees that come from them, differ by at most 21 units in the last place;
  - the hashes of 2 of the 50 worlds differ.
- NumPy does not guarantee identical results across versions and platforms. On other versions the CI runs the unit tests only; no result has been
  repeated there.
- G2 and G4 claim determinism only on the same machine and NumPy build.

### 5.10 Provenance

- v0.1 is a single commit. The revisions S-1 to S-5 recorded in `SPEC.md`, including the choice of η before its
  diagnostic was run, therefore cannot be checked from the git history.
- From v0.2 on, each stage is a separate commit: freeze, salt, run, recomputation, report.
- Commit times are not externally timestamped.
- The freeze manifests of v0.2, v0.3, v0.5 and v0.6 hash the core library, the audit code, `pyproject.toml` and `tests/`.
  These files are kept unchanged so that the manifests still verify.

### 5.11 Who designed and reviewed

- An AI model (Claude, by Anthropic) wrote the design, code, pre-registrations and reports for the author, who made the
  theory decisions.
- The synthetic worlds come from code written by the same model family.
- Separate Claude sessions ran the blind reviews, the independent recomputations and the post-run audits. They had no
  access to the designer's conversation.
- Since December 2026 a model of another family (GPT-6.3 Astra, by OpenAI) also reads texts and code as an adversarial reviewer. The
  designer chooses what it is given, so it is no independent audit.
- No independent human expert has reviewed the design.
