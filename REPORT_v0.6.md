# Tesaron v0.6: report

**Status: final, approved by the author on 2026-12-24 ("Nihai raporu onaylıyorum": I approve the final report), after the post-run recomputation and the blind post-run audit. The verdict and the numbers are those of the run. The post-run recomputation found no disagreement, `reproduce` was byte-identical, and the blind post-run audit changed none of them. It led to
corrections of a draft of this report and to the post hoc comparisons in §7, marked as such. Some sentences were corrected after publication (§11); no number changed.**

- **Author:** Hazar Şimşek (theory and decisions). Design, verification and this report: Claude (main session). Code: `kodlayici` (Sonnet 5.5, from
  2026-12-22 on Sonnet 5.6). The salt, the receipt, the post-run recomputation and the post-run audit: the separate "Independent" session and fresh
  agents started there. Adversarial reviews before the freeze: also GPT-6.3 Astra (OpenAI).
- **Pre-registration:** [`prereg/PREREG_v0.6.md`](prereg/PREREG_v0.6.md), frozen at commit `48e0037` on 2026-12-24. The manifest is `prereg/v06/FREEZE_v0.6.json`
  (432 files); the freeze record, with the salt addendum, is [`prereg/v06/FREEZE_RECORD.md`](prereg/v06/FREEZE_RECORD.md).
- **The run's own files:** `run/v06/run-5cfa967cd6d57d6c/`. `REPORT.txt` there was written by the runner and never changes; this file quotes it.
- **Relation to earlier versions:** v0.2 to v0.5 are closed, and their verdicts stand.

## 1. What was tested

Reading (b) of thesis A-7 says that confidence and accuracy go together. v0.6 tests one part of it, the ordering within a component:

- The relation atoms of a synthetic world are split into four folds. In each of four passes the system learns the reliability degrees of its eight sources from the
  reports on three folds, takes in the reports on the fourth and scores every claim that follows from these and from the class evidence.
- **Not every scored claim is held out.** Of the 26,605 scored claims of the run, 10,990 (41%) are on atoms of the held-out fold; 9,600 (36%) are on class atoms, which
  belong to no fold; 6,015 (23%, all of them derived) are on relation atoms of the other folds.
- Claims fall into three components: OC (class claims with class evidence), OR (relation claims that a source reports) and D (all others, derived by rules).
- **H1, the one confirmatory test:** over 30 eligible worlds, the mean macro-AUC of the final scores (the equal-weight mean of the three component AUCs and
  the four folds) exceeds 0.50. One-sided one-sample t-test, α = 0.05.
- Everything else is descriptive: the learned degrees against the same degrees shuffled inside four matched pairs of sources (H3) and against equal degrees (H2), the band criterion of v0.5 (T-2), the
  sensitivity analyses and the highest-scored claims.

## 2. How the run was protected

| Step | Record |
|---|---|
| Before the freeze | Blind reviews, a gate certificate (Truth_Gate v0.5.1, FALSIFIABLE), two rehearsals of the post-run recomputation on synthetic truth (PREREG §10; the evidence is listed in `prereg/v06/reviews/EVIDENCE_v0.6.md`) |
| Freeze | commit `48e0037a58a9733eaaa35303c35733f668d4857f`, 2026-12-24T15:31:12Z, core hash `534d49f5…3855eea6`; verified in a fresh public clone |
| Salt | one draw by the Independent session at 16:55:41Z, after it had seen the freeze commit on the public `main`; digest published in commit `efc3842`; the raw salt was released to the designer at 16:59:41Z, after the session had read the digest in the public repository |
| Test | `run_v06 test` on `2a34bf1`, once, 17:07:24Z to 17:29:23Z, exit status 0; 30 eligible worlds in 30 attempts. The package records the seven checks before the run and `f6_ok`; that F1 to F5, F7 and F8 passed follows from the frozen code, which gives no valid outcome if one fails |
| Hash before reading | the SHA-256 of `RUN_MANIFEST.json` (`97dd10e5…25ff88f5`) went to the Independent session, which recorded it with the run log at 17:30:01Z. The designer called `report` at 17:30:19Z, by the transcript of that session (§9) |
| Results | commit `861591b`, pushed together with the salt commit |
| Reproduction | `run_v06 reproduce` in a fresh clone of the public repository at `861591b`, 17:31:58Z to 17:52:42Z, exit status 0: the recomputed manifest has the same SHA-256 (`REPRODUCED: byte-identical`) |
| Post-run recomputation | §4 |
| Post-run audit | §10 |

## 3. Verdict

The fixed wording, as the runner printed it:

> H1 is supported: the equal-weight macro-AUC of the learned system's final scores exceeds the chance reference 0.50 (mean 0.686 over 30 eligible worlds; one-sided one-sample t-test, t(29) = 25.69, p < 0.0001, α = 0.05; one-sided 95% bootstrap lower bound 0.674). On average over the components, folds and worlds, each with equal weight, the system scores ordered reference-correct above reference-incorrect claims of the same component more often than the reverse. This does not show that the discrimination comes from the learned source degrees.
>
> Zero-variance case: did not occur.

**The scope of H1:**

> Under the prespecified synthetic world-generating distribution and evaluation protocol, v0.6 tests confirmatorily the ordinal discrimination of the L arm's final system scores within the OC/OR/D components, through whether the equal-weight macro-AUC exceeds the chance reference of 0.50.
>
> This result does not by itself show that the ordinal discrimination comes from the learned source degrees, that the source degrees add a contribution over the architecture, or that the correct source assignment is superior to a random assignment.
>
> H1 is not independent confirmatory evidence that the learned source degrees carry source-specific accuracy information. Nor does it test the cross-layer OC–OR–D ordering or global ordinal monotonicity over all claims.
>
> A macro-AUC above 0.50 is compatible with accuracy deteriorating at the highest scores, including within a component. H1 gives no guarantee about the error rate of the highest-scored claims.
>
> Because of H3's descriptive status in v0.6, the H1 result will not be interpreted as a source-specific learning contribution.

**The expected result, as pre-registered:**

> On the basis of the previously known v0.5 results and the present architectural considerations, support for H1 (rejection of H0) may be expected. Such an outcome would support the first part of A-7(b), the within-component ordinal discrimination of the learned system's final scores. It would not answer the second part, the main forward-looking scientific claim: whether learned source-specific reliability degrees carry accuracy information beyond the architecture and structural reporting opportunities. v0.6 cannot test that claim confirmatorily; H3 is descriptive following the K0 diagnosis in plasmode run 3, regardless of H1's result.
>
> H1 nevertheless remains the prespecified and only confirmatory test. If H1 is not supported (H0 is not rejected), this would be a finding against the expected ordinal discrimination at the size the design was planned for (a macro-AUC of 0.556) and would warrant reassessment of the current ordinal-validity expectation. It would not exclude a smaller discrimination, and non-rejection alone does not establish that ordinal validity is absent.
>
> The expectation concerning H1 reflects information already known from v0.5 and the present architecture. It does not constitute knowledge of the v0.6 result or justify subsequent design adaptation.

**The components:**

> Component AUCs of the learned system over 30 eligible worlds (a world's component AUC is the mean of its four folds' component AUCs):
>
> OC: mean 0.882, SD 0.031, median 0.879, Q1 0.867, Q3 0.904
>
> OR: mean 0.621, SD 0.083, median 0.626, Q1 0.571, Q3 0.670
>
> D: mean 0.555, SD 0.073, median 0.548, Q1 0.504, Q3 0.606
>
> H1 does not require each component to exceed 0.50.

**The mirror identity:**

> The component-wise reversal identity was verified: the reversed-score macro-AUC equals 1 − a, and the corresponding one-sample t-statistic equals −t. The reversal is an implementation-correctness check, not a separate inferential hypothesis test; no independent rejection criterion is applied.

## 4. The post-run recomputation (PRR)

**Complete, with no disagreement.** A fresh agent of the Independent session (task `tesaron_v06_prr`, agent `a9f086145e8fe7087`) recomputed the numbers behind the verdict and
its printed blocks from the run's `F3_INPUTS/`, with its own code, the Python standard library and the frozen instructions. It did not see the run's numbers. The
Independent session then ran the frozen comparison (`audit/v06/f3/compare.py`) against `RESULTS.json`:

| | |
|---|---|
| Status | `status complete; withdrawn blocks: none` |
| Confirmed, withdrawn, open | none, none, none |
| Values | `compare.py` compares every field. A direct count, made by the Independent session and again by the designer, gives 143,884 single values; all are equal as strings except p (8.427925584491926e-22 in the run, 8.427925584491927e-22 in the recomputation; the tolerance is 10⁻¹² absolute) |
| Identities checked in the run's own file | 14, none failed |
| Input checks | 153 checks and 33 files, none failed; the same report before the agent as the comparison used |
| The register of agents | one line: PRR agent, first attempt; folder `E:\Independent\tasks\tesaron_v06_prr`; 17:34:27Z, before its start. No format correction, no second agent |

**The records** are in `run/v06/prr/`: the order, the starting message, the register, the input check, `COMPARE_1.json` (SHA-256 `00e2d9cf…c612c995`), the final
record (`a0e989e6…7f276f11`) and the agent's output with its code (`PRR_RESULT.json`: `3b191492…feca9bb`). The report of the format check compares with synthetic
data and is kept, not published; the final record names its hash and the three fields that were read. The agent's transcript is kept and not published; its SHA-256 as it is:
`33cc62bfc345969943ff31bd85f96c6d7a9d884b860bcab915fc9e27899b0708`.

No notice of PREREG §4 applies. The designer repeated the comparison with the same result. The agent's transcript shows no network, no git and no other agent; its one read outside
its folder was the status log of its own background command.

The PRR does not cover the seeds and the step from a seed to an array, world generation and validity, the class units and the row selection of the encoder, the in-run controls F1 to F8, the further
descriptive analyses and the wording of the report (PREREG §6.1). The audit of §10 covered the seeds, the arrays, the truth map, the class degrees, the further analyses and the wording with its own code; the worlds and the row selection it
generated again with the frozen code. The controls F1 to F8 rest on the run and on `reproduce`.

## 5. The descriptive comparisons

### H3: learned degrees against degrees shuffled within matched pairs

> Delta_H3,w = M_w(L) − M_w(S) over 30 eligible worlds (matched within-pair comparison; the S value is the mean of the 16 within-pair permutations):
>
> world value (macro-AUC): mean 0.013, SD 0.016, median 0.014, Q1 0.005, Q3 0.020
>
> OC: mean 0.000, SD 0.001, median 0.000, Q1 0.000, Q3 0.001
>
> OR: mean 0.036, SD 0.044, median 0.041, Q1 0.017, Q3 0.065
>
> D: mean 0.001, SD 0.006, median 0.001, Q1 -0.003, Q3 0.005
>
> The matched within-pair H3 comparison is reported descriptively and independently of H1. In Run 3's opportunity-conditional κ = 0 K0 diagnostic, the historical sequential rule R1 ∩ R3 was met in 763 of 2,000 simulated experiments at N = 30. This shows that the historical sequential criterion can be met under this diagnostic setup. Accordingly, the observed L–S difference is not treated as confirmatory evidence of source-specific accuracy-reliability learning. K0 is not the full H3 null, not a nominal type-I calibration, and not a correction distribution; it is not subtracted from the H3 difference.
>
> No bootstrap confidence interval or inferential uncertainty statement is produced for H3.
>
> K0 is a separate historical plasmode diagnostic of Run 3 (its one-sided 95% Wilson upper bound was 0.3995); it was not computed on this run's worlds.

### H2: learned degrees against equal degrees

```text
Levels of the arms E and S over 30 eligible worlds:
E, world value (macro-AUC): mean 0.636, SD 0.028, median 0.637, Q1 0.617, Q3 0.653
E, OC: mean 0.881, SD 0.031, median 0.877, Q1 0.866, Q3 0.902
E, OR: mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500
E, D: mean 0.528, SD 0.078, median 0.526, Q1 0.471, Q3 0.585
S, world value (macro-AUC): mean 0.674, SD 0.033, median 0.674, Q1 0.649, Q3 0.698
S, OC: mean 0.882, SD 0.031, median 0.878, Q1 0.868, Q3 0.903
S, OR: mean 0.585, SD 0.060, median 0.578, Q1 0.548, Q3 0.631
S, D: mean 0.554, SD 0.072, median 0.552, Q1 0.502, Q3 0.605
Arm E gives every source the same degree, so its AUC_OR is 0.50 by construction; arm S permutes the learned degrees within matched pairs. Their levels are printed so that the level of L is not read alone.
ΔH2 = ΔH3 + ΔHeterogeneity on the same worlds (an identity of the means); the S–E difference is never called a pure architectural effect.
ΔHeterogeneity is the contribution of degree heterogeneity under random within-pair assignment and max aggregation.
Number of eligible worlds: 30.
ΔH2 = AUC_L − AUC_E, ΔH3 = AUC_L − AUC_S, ΔHeterogeneity = AUC_S − AUC_E over 30 eligible worlds:
world value (macro-AUC): identity of the means holds exactly (ΔH2 0.050 = ΔH3 0.013 + ΔHeterogeneity 0.037)
  ΔH2: mean 0.050, SD 0.028, median 0.050, Q1 0.030, Q3 0.068
  ΔH3: mean 0.013, SD 0.016, median 0.014, Q1 0.005, Q3 0.020
  ΔHeterogeneity: mean 0.037, SD 0.020, median 0.035, Q1 0.026, Q3 0.052
OC: identity of the means holds exactly (ΔH2 0.001 = ΔH3 0.000 + ΔHeterogeneity 0.001)
  ΔH2: mean 0.001, SD 0.002, median 0.000, Q1 0.000, Q3 0.001
  ΔH3: mean 0.000, SD 0.001, median 0.000, Q1 0.000, Q3 0.001
  ΔHeterogeneity: mean 0.001, SD 0.001, median 0.000, Q1 0.000, Q3 0.001
OR: identity of the means holds exactly (ΔH2 0.121 = ΔH3 0.036 + ΔHeterogeneity 0.085)
  ΔH2: mean 0.121, SD 0.083, median 0.126, Q1 0.071, Q3 0.170
  ΔH3: mean 0.036, SD 0.044, median 0.041, Q1 0.017, Q3 0.065
  ΔHeterogeneity: mean 0.085, SD 0.060, median 0.078, Q1 0.048, Q3 0.131
D: identity of the means holds exactly (ΔH2 0.027 = ΔH3 0.001 + ΔHeterogeneity 0.026)
  ΔH2: mean 0.027, SD 0.013, median 0.029, Q1 0.016, Q3 0.037
  ΔH3: mean 0.001, SD 0.006, median 0.001, Q1 -0.003, Q3 0.005
  ΔHeterogeneity: mean 0.026, SD 0.013, median 0.024, Q1 0.016, Q3 0.037
Two-sided 95% percentile bootstrap intervals, world level (descriptive; none for ΔH3, none per component):
ΔH2 [0.039, 0.059]
ΔHeterogeneity [0.030, 0.044]
```

The identity was checked on the unrounded values; the rounded numbers need not add up. (This sentence is the one of PREREG §9, "Sentences of the run's own report", 2.)

**How to read S.** Arm S keeps the two learned degrees of each of four matched pairs of sources and exchanges them only inside the pair. It can therefore keep useful learned information
about the differences between the pairs. So ΔH3 does not compare the learned with an unrestricted random assignment, and ΔHeterogeneity need not be free of learned information (§7).

### HB

> Plasmode run 3, H1 boundary (π = 1): 111 of 2,000 rejections at N = 30 (0.0555); 6,005 of 110,000 over the N grid (0.0546); the 55 grid points share the same power bank and are not independent experiments. No criterion was prespecified for HB. These results are reported descriptively and do not alter the H1 threshold or sample size.

### The highest-scored claims (PREREG §3.3, V1)

Descriptive, defined before the run, computed after it, from the published package with the frozen script `audit/v06/highest_scored.py`. The script first
reproduced all 360 published component AUCs. Its output with all counts is `run/v06/highest_scored/HIGHEST_SCORED.json`. The set holds, per fold and component, the claims at or above the score of the claim at the 10% rank, with all
ties. Summaries over the 30 worlds (each world is the mean of its four folds):

| Component | Quantity | Mean | SD | Median | Q1 | Q3 |
|---|---|---|---|---|---|---|
| OC | error rate of the component | 0.600 | 0.055 | 0.633 | 0.550 | 0.633 |
| OC | error rate of the highest-scored set | 0.010 | 0.032 | 0.000 | 0.000 | 0.000 |
| OC | difference | -0.590 | 0.067 | -0.617 | -0.633 | -0.550 |
| OC | share of the claims in the set | 0.101 | 0.004 | 0.100 | 0.100 | 0.100 |
| OR | error rate of the component | 0.294 | 0.040 | 0.291 | 0.266 | 0.323 |
| OR | error rate of the highest-scored set | 0.176 | 0.117 | 0.131 | 0.079 | 0.237 |
| OR | difference | -0.118 | 0.103 | -0.142 | -0.181 | -0.045 |
| OR | share of the claims in the set | 0.215 | 0.028 | 0.211 | 0.200 | 0.227 |
| D | error rate of the component | 0.458 | 0.104 | 0.463 | 0.391 | 0.543 |
| D | error rate of the highest-scored set | 0.209 | 0.119 | 0.217 | 0.125 | 0.310 |
| D | difference | -0.249 | 0.082 | -0.222 | -0.320 | -0.190 |
| D | share of the claims in the set | 0.135 | 0.017 | 0.131 | 0.122 | 0.143 |

A mean over worlds can hide a single world: in OR the set was not better than the component in 3 of the 30 worlds, in OC and D in none. In OR nearly every score is one of the eight source degrees, so ties are frequent and the set holds 21.5% of the claims on average, not 10%. The analysis has no
test and no success criterion, and it cannot change H1 or its reading.

## 6. The further descriptive analyses and the reading

As the runner printed them:

```text
Number of eligible worlds: 30.

Sensitivity arms E_min and E_max (T5; descriptive; no ordering of the arms is assumed)
Number of evaluable worlds: 30
E_min: world value M_w mean 0.641, SD 0.027, median 0.640, Q1 0.618, Q3 0.657
E_min: ΔH2 = M_w(L) − M_w(E_min) mean 0.045, SD 0.028, median 0.045, Q1 0.029, Q3 0.061
E_min: ΔHeterogeneity = M_w(S) − M_w(E_min) mean 0.032, SD 0.020, median 0.031, Q1 0.020, Q3 0.047
E_max: world value M_w mean 0.631, SD 0.030, median 0.630, Q1 0.607, Q3 0.651
E_max: ΔH2 = M_w(L) − M_w(E_max) mean 0.055, SD 0.027, median 0.057, Q1 0.040, Q3 0.073
E_max: ΔHeterogeneity = M_w(S) − M_w(E_max) mean 0.043, SD 0.019, median 0.044, Q1 0.031, Q3 0.057

Other arms (world value and component AUCs, summarized over worlds)
in-sample learned arm: 30 world(s)
  world value: mean 0.693, SD 0.037, median 0.693, Q1 0.670, Q3 0.721
  OC: mean 0.881, SD 0.032, median 0.877, Q1 0.865, Q3 0.903
  OR: mean 0.644, SD 0.049, median 0.645, Q1 0.605, Q3 0.681
  D: mean 0.553, SD 0.078, median 0.558, Q1 0.504, Q3 0.610
true-reliability reference arm: 30 world(s)
  world value: mean 0.725, SD 0.030, median 0.719, Q1 0.702, Q3 0.736
  OC: mean 0.885, SD 0.031, median 0.879, Q1 0.870, Q3 0.904
  OR: mean 0.710, SD 0.052, median 0.711, Q1 0.670, Q3 0.743
  D: mean 0.579, SD 0.071, median 0.579, Q1 0.531, Q3 0.639

Pooled AUC of the L arm only (all claims of a fold in one set; mean of the four folds per world; no confirmatory evidence of cross-component ordering)
pooled AUC: mean 0.726, SD 0.048, median 0.735, Q1 0.696, Q3 0.762

Source-path-sensitive subset (s_all1 differs from s_class; the same mask in every arm; arms L, S, E, IN, TRUE)
Worlds: 30; kept claims by component OC 715, OR 9198, D 7865; claims removed 8827 in 30 world(s).
arm L, world value: mean 0.584, SD 0.043, median 0.577, Q1 0.551, Q3 0.610; undefined in 20 world(s)
arm L, OC: mean 0.679, SD 0.086, median 0.672, Q1 0.639, Q3 0.754; undefined in 20 world(s)
arm L, OR: mean 0.621, SD 0.083, median 0.626, Q1 0.571, Q3 0.670
arm L, D: mean 0.516, SD 0.115, median 0.477, Q1 0.453, Q3 0.606
arm S, world value: mean 0.572, SD 0.055, median 0.575, Q1 0.540, Q3 0.613; undefined in 20 world(s)
arm S, OC: mean 0.662, SD 0.111, median 0.666, Q1 0.584, Q3 0.762; undefined in 20 world(s)
arm S, OR: mean 0.585, SD 0.060, median 0.578, Q1 0.548, Q3 0.631
arm S, D: mean 0.515, SD 0.116, median 0.482, Q1 0.439, Q3 0.603
arm E, world value: mean 0.519, SD 0.063, median 0.547, Q1 0.451, Q3 0.562; undefined in 20 world(s)
arm E, OC: mean 0.623, SD 0.120, median 0.642, Q1 0.584, Q3 0.687; undefined in 20 world(s)
arm E, OR: mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500
arm E, D: mean 0.463, SD 0.121, median 0.445, Q1 0.363, Q3 0.577
arm IN, world value: mean 0.588, SD 0.051, median 0.588, Q1 0.538, Q3 0.639; undefined in 20 world(s)
arm IN, OC: mean 0.663, SD 0.096, median 0.661, Q1 0.619, Q3 0.729; undefined in 20 world(s)
arm IN, OR: mean 0.644, SD 0.049, median 0.645, Q1 0.605, Q3 0.681
arm IN, D: mean 0.516, SD 0.121, median 0.491, Q1 0.429, Q3 0.616
arm TRUE, world value: mean 0.632, SD 0.038, median 0.631, Q1 0.602, Q3 0.659; undefined in 20 world(s)
arm TRUE, OC: mean 0.676, SD 0.084, median 0.665, Q1 0.605, Q3 0.754; undefined in 20 world(s)
arm TRUE, OR: mean 0.710, SD 0.052, median 0.711, Q1 0.670, Q3 0.743
arm TRUE, D: mean 0.541, SD 0.119, median 0.513, Q1 0.473, Q3 0.645
L − S, world value: mean 0.012, SD 0.033, median 0.007, Q1 -0.009, Q3 0.018; undefined in 20 world(s)
L − S, OC: mean 0.017, SD 0.043, median 0.003, Q1 0.000, Q3 0.007; undefined in 20 world(s)
L − S, OR: mean 0.036, SD 0.044, median 0.041, Q1 0.017, Q3 0.065
L − S, D: mean 0.001, SD 0.010, median 0.001, Q1 -0.004, Q3 0.007

Assignment-sensitive subset (max over the 16 permutations of L's degrees exceeds the min; ε = 0; one mask per world-fold, the same in every arm; arms L, S, E, IN, TRUE)
Worlds: 30; kept claims by component OC 201, OR 8364, D 2794; claims removed 15246 in 30 world(s).
arm L, world value: mean 0.525, SD undefined, median 0.525, Q1 0.525, Q3 0.525; undefined in 29 world(s)
arm L, OC: mean 0.562, SD undefined, median 0.562, Q1 0.562, Q3 0.562; undefined in 29 world(s)
arm L, OR: mean 0.604, SD 0.083, median 0.617, Q1 0.552, Q3 0.660
arm L, D: mean 0.705, SD 0.125, median 0.702, Q1 0.629, Q3 0.800; undefined in 2 world(s)
arm S, world value: mean 0.541, SD undefined, median 0.541, Q1 0.541, Q3 0.541; undefined in 29 world(s)
arm S, OC: mean 0.539, SD undefined, median 0.539, Q1 0.539, Q3 0.539; undefined in 29 world(s)
arm S, OR: mean 0.563, SD 0.055, median 0.564, Q1 0.534, Q3 0.609
arm S, D: mean 0.677, SD 0.105, median 0.687, Q1 0.599, Q3 0.757; undefined in 2 world(s)
arm E, world value: mean 0.531, SD undefined, median 0.531, Q1 0.531, Q3 0.531; undefined in 29 world(s)
arm E, OC: mean 0.625, SD undefined, median 0.625, Q1 0.625, Q3 0.625; undefined in 29 world(s)
arm E, OR: mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500
arm E, D: mean 0.490, SD 0.029, median 0.500, Q1 0.477, Q3 0.500; undefined in 2 world(s)
arm IN, world value: mean 0.572, SD undefined, median 0.572, Q1 0.572, Q3 0.572; undefined in 29 world(s)
arm IN, OC: mean 0.625, SD undefined, median 0.625, Q1 0.625, Q3 0.625; undefined in 29 world(s)
arm IN, OR: mean 0.628, SD 0.049, median 0.633, Q1 0.594, Q3 0.664
arm IN, D: mean 0.686, SD 0.125, median 0.696, Q1 0.615, Q3 0.752; undefined in 2 world(s)
arm TRUE, world value: mean 0.532, SD undefined, median 0.532, Q1 0.532, Q3 0.532; undefined in 29 world(s)
arm TRUE, OC: mean 0.375, SD undefined, median 0.375, Q1 0.375, Q3 0.375; undefined in 29 world(s)
arm TRUE, OR: mean 0.694, SD 0.052, median 0.688, Q1 0.647, Q3 0.732
arm TRUE, D: mean 0.737, SD 0.120, median 0.713, Q1 0.645, Q3 0.836; undefined in 2 world(s)
L − S, world value: mean -0.016, SD undefined, median -0.016, Q1 -0.016, Q3 -0.016; undefined in 29 world(s)
L − S, OC: mean 0.023, SD undefined, median 0.023, Q1 0.023, Q3 0.023; undefined in 29 world(s)
L − S, OR: mean 0.041, SD 0.048, median 0.044, Q1 0.017, Q3 0.072
L − S, D: mean 0.027, SD 0.053, median 0.033, Q1 -0.018, Q3 0.078; undefined in 2 world(s)

Contested atoms, L arm only (R1-15)
D|OC: number of evaluable worlds 30; mean 0.758, SD 0.087, median 0.750, Q1 0.700, Q3 0.825
D|OC: eligible contested atom-passes per world (four folds pooled): 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80
D|OR: number of evaluable worlds 27; mean 0.761, SD 0.275, median 0.875, Q1 0.637, Q3 1.000
D|OR: eligible contested atom-passes per world (four folds pooled): 5, 2, 10, 8, 0, 6, 11, 4, 3, 20, 2, 5, 10, 2, 3, 1, 1, 14, 0, 4, 9, 0, 18, 2, 3, 6, 4, 12, 2, 10
Contested atom-passes with no correct side (not eligible, left out of every denominator), per world: 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

≥ 5/≥ 5 sensitivity (a descriptive size; no p-value, no critical value, no decision, no bootstrap interval)
Worlds remaining: 30 of 30; removed 0.
Removals by component and fold (worlds failing the condition in that cell): D fold 0 0, D fold 1 0, D fold 2 0, D fold 3 0, OC fold 0 0, OC fold 1 0, OC fold 2 0, OC fold 3 0, OR fold 0 0, OR fold 1 0, OR fold 2 0, OR fold 3 0
N = 30: M = 0.686, s_M = 0.040, t = 25.69
Zero-variance case: did not occur.
The descriptive analyses on the subset (mean, SD, median, Q1–Q3 and the H2 decomposition only):
  component AUC OC: mean 0.882, SD 0.031, median 0.879, Q1 0.867, Q3 0.904
  component AUC OR: mean 0.621, SD 0.083, median 0.626, Q1 0.571, Q3 0.670
  component AUC D: mean 0.555, SD 0.073, median 0.548, Q1 0.504, Q3 0.606
  Δ_H3,w on the subset: mean 0.013, SD 0.016, median 0.014, Q1 0.005, Q3 0.020
  ΔH2 on the subset: mean 0.050, SD 0.028, median 0.050, Q1 0.030, Q3 0.068
  ΔH3 on the subset: mean 0.013, SD 0.016, median 0.014, Q1 0.005, Q3 0.020
  ΔHeterogeneity on the subset: mean 0.037, SD 0.020, median 0.035, Q1 0.026, Q3 0.052

Safety-wall sensitivity (both polarities of every target atom of the training S-12 closure removed; the same mask in every arm; arms L, S, E, IN, TRUE)
Worlds: 30; kept claims by component OC 4098, OR 7551, D 5615; claims removed 9341 in 30 world(s).
arm L, world value: mean 0.595, SD 0.060, median 0.600, Q1 0.547, Q3 0.628
arm L, OC: mean 0.703, SD 0.109, median 0.697, Q1 0.650, Q3 0.758
arm L, OR: mean 0.622, SD 0.079, median 0.631, Q1 0.576, Q3 0.676
arm L, D: mean 0.460, SD 0.105, median 0.449, Q1 0.402, Q3 0.523
arm S, world value: mean 0.581, SD 0.054, median 0.584, Q1 0.546, Q3 0.612
arm S, OC: mean 0.703, SD 0.109, median 0.697, Q1 0.650, Q3 0.758
arm S, OR: mean 0.583, SD 0.056, median 0.580, Q1 0.544, Q3 0.631
arm S, D: mean 0.459, SD 0.106, median 0.456, Q1 0.393, Q3 0.514
arm E, world value: mean 0.545, SD 0.051, median 0.542, Q1 0.507, Q3 0.583
arm E, OC: mean 0.702, SD 0.109, median 0.697, Q1 0.650, Q3 0.758
arm E, OR: mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500
arm E, D: mean 0.434, SD 0.110, median 0.418, Q1 0.364, Q3 0.501
arm IN, world value: mean 0.601, SD 0.059, median 0.604, Q1 0.559, Q3 0.634
arm IN, OC: mean 0.703, SD 0.109, median 0.697, Q1 0.650, Q3 0.758
arm IN, OR: mean 0.640, SD 0.058, median 0.640, Q1 0.599, Q3 0.685
arm IN, D: mean 0.461, SD 0.108, median 0.468, Q1 0.395, Q3 0.531
arm TRUE, world value: mean 0.629, SD 0.056, median 0.618, Q1 0.585, Q3 0.661
arm TRUE, OC: mean 0.703, SD 0.109, median 0.699, Q1 0.650, Q3 0.761
arm TRUE, OR: mean 0.708, SD 0.053, median 0.713, Q1 0.677, Q3 0.742
arm TRUE, D: mean 0.477, SD 0.103, median 0.466, Q1 0.411, Q3 0.551
L − S, world value: mean 0.013, SD 0.015, median 0.015, Q1 0.004, Q3 0.021
L − S, OC: mean 0.000, SD 0.000, median 0.000, Q1 0.000, Q3 0.000
L − S, OR: mean 0.039, SD 0.045, median 0.047, Q1 0.009, Q3 0.060
L − S, D: mean 0.001, SD 0.005, median 0.001, Q1 -0.003, Q3 0.003

T-2 (secondary, descriptive; never merged with H1)
T-2-L (degrees learned in-sample on the whole D_derive, floor 0.50, three bands, at least 20 statements per band, tolerance 1/20):
Planned worlds: 30
Defined worlds: 30
Undefined worlds: 0
HOLDS among defined worlds: 26
Wilson lower bound by v0.5's rule, L(H_d, N_d): 0.7340
Conservative lower bound over all 30 worlds, L(H_d, N): 0.7340
Main T-2 decision (v0.5's rule): not HOLDS
H_min(N_d) = 28 HOLDS needed among 30 defined worlds
T-2-Flat (v0.5's flat-profile benchmark, no common degree): over 30 defined worlds, sum of P_w 20.617, q_95 25, probability of at least 26 HOLDS 0.0209; statements 17293, wrong 7794
T-2-S (the learned degrees shuffled among the sources, 20 permutations per world; the seeds of the perm role): over 30 worlds with a defined T-2-L, HOLDS in 26; sum of h_w = H_w / 20 18.80; undefined permutations 0; one-sided Poisson-binomial probability of at least 26 HOLDS (corrected probabilities (H_w + 1) / 21) 0.0044
This probability is a descriptive summary, not a randomization test: it treats each world's corrected share as exact, and the correction counts the observed assignment as a success in every world.
The cross-fitted T-2 (per evaluation fold, the fold's own atoms; four rows, never pooled):
  fold 0: HOLDS 11, FAILS 7, undefined 12, evaluable 18; Wilson lower bound of the HOLDS proportion over the defined results 0.4198; descriptive; not a T-2 decision; not compared with v0.5
  fold 1: HOLDS 8, FAILS 9, undefined 13, evaluable 17; Wilson lower bound of the HOLDS proportion over the defined results 0.2896; descriptive; not a T-2 decision; not compared with v0.5
  fold 2: HOLDS 12, FAILS 6, undefined 12, evaluable 18; Wilson lower bound of the HOLDS proportion over the defined results 0.4731; descriptive; not a T-2 decision; not compared with v0.5
  fold 3: HOLDS 10, FAILS 7, undefined 13, evaluable 17; Wilson lower bound of the HOLDS proportion over the defined results 0.3934; descriptive; not a T-2 decision; not compared with v0.5

Structural reports (counts only; per world-fold min, median and max over worlds and folds)
Claims in the universe: min 161, median 209.5, max 430
OC: claims min 60, median 60.0, max 60; source-independent claims min 44, median 55.0, max 60; training-closure overlap min 15, median 25.0, max 38
OR: claims min 54, median 77.0, max 100; source-independent claims min 0, median 0.0, max 0; training-closure overlap min 0, median 11.0, max 55
D: claims min 34, median 68.5, max 299; source-independent claims min 13, median 20.0, max 20; training-closure overlap min 10, median 31.0, max 166
D by deriving rule (a claim derived by several rules counts under each): R2 min 4, median 10.0, max 134; R3 min 2, median 10.0, max 139; R4 min 0, median 7.5, max 139; R5 min 3, median 11.0, max 78; R6 min 20, median 20.0, max 20
D by polarity: NEG min 23, median 31.0, max 98; POS min 9, median 34.0, max 273
Contested atoms: D|OC min 20, median 20.0, max 20, D|OR min 0, median 1.0, max 9
R4 ground instances: min 0, median 13.5, max 1488
OC: correct claims per world-fold min 20, median 22.0, max 32; wrong claims min 28, median 38.0, max 40
OR: correct claims per world-fold min 36, median 54.0, max 68; wrong claims min 11, median 23.0, max 37
D: correct claims per world-fold min 15, median 36.0, max 141; wrong claims min 7, median 30.0, max 164
Selection: 30 of 30 valid worlds eligible, 30 attempts.
```

**H1 and T-2 together** (the pre-registered reading table; T-2 cannot change H1 or H3):

T-2 cannot change any result of H1 or H3, or its reading.
| H1 | T-2-L (in-sample) | Reading |
|---|---|---|
| supported | holds | Ordinal discrimination on average over the components and non-deterioration by the band criterion are both observed. |
| supported | fails | Ordinal discrimination on average over the components is observed, but the band behaviour at the 0.50 floor did not meet the T-2 condition. |
| not supported | holds | Non-deterioration by the band criterion is observed, but ordinal discrimination on average over the components is not confirmed. |
| not supported | fails | Neither measurement met its own success condition. |
Applicable row: H1 supported, T-2 fails: Ordinal discrimination on average over the components is observed, but the band behaviour at the 0.50 floor did not meet the T-2 condition.

## 7. What the results show and what they do not

- **H1 is supported.** All 30 worlds have a macro-AUC above 0.50 (lowest 0.581, highest 0.759). The pre-registration expected this from v0.5 and from the architecture.
- **The verdict says little about the learned degrees.** The size of t (25.69) is the mean excess over 0.50 in standard errors; a larger t need not mean a higher AUC.
  The post-run audit asked which other degrees would have passed the same test on the same worlds, and the designer recomputed the answer. These comparisons were chosen after
  the results were known; they are no result of the study and have no verdict:

  | Source degrees | Mean macro-AUC | t | Worlds above 0.50 | OC | OR | D |
  |---|---|---|---|---|---|---|
  | learned (arm L, H1) | 0.686 | 25.7 | 30 | 0.882 | 0.621 | 0.555 |
  | equal (arm E) | 0.636 | 26.9 | 30 | 0.881 | 0.500 | 0.528 |
  | the learned degrees permuted at random over all eight sources | 0.656 | 30.2 | 30 | 0.882 | 0.536 | 0.550 |
  | the learned degrees inverted (the best source gets the lowest) | 0.623 | 18.4 | 30 | 0.882 | 0.439 | 0.547 |

  A system that ranks its sources backwards would have been reported with the same sentence, "H1 is supported". The main reason is OC: it is one third of the macro-AUC, it
  stayed near 0.88 in every assignment examined here, and it rests on class evidence that starts from the generator's true prototypes. The scope text of H1 (§3) says that the
  verdict does not show where the discrimination comes from; these numbers show how far that goes.
- **The three components.** OC (0.882) carries 68% of the distance from 0.50. OR is at 0.621, with 2 of 30 worlds at or below 0.50; D is at 0.555, with 7 of 30.
- **OR is a mixture** (post hoc, found by the audit). For the 2,982 positive claims the AUC is 0.886, for the 6,216 negative ones (68%) it is 0.495, close to
  chance. In these worlds a true base atom is reported 25 times as often as a false one (rates 0.75 and 0.03), and the score takes the
  highest degree among the reporters, so a claim with more reporters has more chances of a high score. This may account for part of the 0.886; how much was not measured.
- **What the learned degrees add is not established.** Against equal degrees the macro-AUC is higher by 0.050, against the degrees swapped inside matched pairs by 0.013, and
  against the degrees permuted over all eight sources by 0.030 (post hoc; positive in 25 of 30 worlds). The last difference comes from OR (0.621 against 0.536) far more than from D (0.555 against 0.550).
  None of these has a test. In the K0 diagnostic before the run, opportunity and coverage information alone could produce an apparent matched advantage; it does not say how much of the observed one
  this explains. The open part of A-7 (b) stays open.
- **The band criterion did not hold.** T-2-L, with degrees learned on the same reports, held in 26 of 30 worlds, and 28 were needed. In the cross-fitted version it held in 11 of 18, 8 of
  17, 12 of 18 and 10 of 17 evaluable worlds of the four folds; 12 or 13 worlds per fold are undefined. v0.5's T-2 was not demonstrated either (40 of 50).
- **Under the safety-wall mask D falls below 0.50** (0.460). The mask removes the claims exposed to the training closure and changes the make-up of every component, so
  this is no estimate of the primary D value. It does say that the 0.555 of D is not robust to that choice; under the mask even the true reliabilities give 0.477. In the source-path-sensitive subset (§6) the
  macro-AUC is 0.584, defined in only 10 worlds.
- **D is mostly not held out.** Of its 10,207 scored claims, 2,400 are class claims; of the 7,807 relation claims, 6,015 (77%) are on atoms of the other folds.
- **The highest scores had fewer errors** than their component, on average over the worlds, in all three components (§5). H1 alone does not guarantee this.
- What follows from this for A-7, and which test could separate the learned degrees from the architecture, is the author's decision; this report does not make it.

## 8. Limitations

The author's block. PREREG §9 ("Sentences of the run's own report", 1) replaces its two sentences on the level of the H1 test; `REPORT.txt` keeps the old ones:

> These results come from synthetic worlds generated by code written by the same model family that designed and coded the system. The decoder was given the true rules. The class evidence, on which OC and part of D rest, starts from the generator's true class prototypes and uses its true noise level; it is not learned from the sources. The results say nothing about natural-language input or about calibration.
>
> The 5% level of the H1 test is nominal. It assumes that the t distribution describes the standardized mean of 30 world values when their expectation is 0.50; this has not been established for the system's own scores.
>
> The estimator's conflict handling, like the decoder's, is supplied with the true rules. Neither H1 nor H3 identifies the contribution of rule-mediated conflict relative to direct disagreement in estimating source degrees. There is one world generator (D4); the worlds and the system come from one model family. Unseen sources are not tested (D3), and no open-world generalization is evaluated. Class evidence is a shared context: OC is not held out and is scored in every evaluation pass. Cross-fold logical dependence is limited, not removed; the safety wall addresses only the direct training-closure overlap. The estimand depends on the eligibility rule (D2.4), the four-fold atom-cluster design (F = 4), and the generation settings (m = 4, ω = 1). H1 is within-component: it does not test cross-component ordering or isolate the contribution of the learned source degrees. H3 is descriptive and is reported independently of H1. In Run 3's simulated plasmode experiments, the historical sequential rejection rule (R1 ∩ R3), requiring a rejection by the H1 test followed by one by the H3 test, was met in 763 of 2,000 opportunity-conditional (κ = 0) K0 experiments (38.15%) at N = 30. This is a diagnostic of that historical sequential rule under K0; it is neither the full H3 null nor an estimate of the nominal type-I error, and it is not an inferential result for the current descriptive H3 analysis. It is not subtracted from or used to correct the H3 contrast. It indicates that opportunity and coverage information can produce an apparent matched within-pair L–S difference even at κ = 0 under this diagnostic setup. T-2-L is in-sample and provides no evidence about unseen data; the cross-fitted T-2 is descriptive. Neither provides evidence about unseen sources or worlds from another generator.

From the post-run audit, not part of the author's block:

- H1 does not test whether the learned degrees are assigned correctly; even the inverted assignment passed it (§7).
- The class degrees behind OC are taken as given by F1 to F8 and by the PRR. The audit recomputed all 1,800 with its own code (agreement within 3 · 10⁻¹⁵).
- The ≥ 5/≥ 5 sensitivity analysis keeps all 30 worlds, so it repeats the main numbers and tests nothing. Eligibility rejected no world.
- The validity rule for a world uses the size of its set of derivable true atoms, so the truth takes part in it before the labels are read. No world was rejected.
- The audit's agent comes from the model family that designed and coded the study.

## 9. Attested by records, not proven

The following rest on the records and transcripts of the sessions, which run in one account on one machine:

- the salt was drawn once;
- nobody computed the result before the run, and nobody read a result between the end of the run (17:29:23Z) and the receipt (17:30:01Z). From the release of the raw salt (16:59:41Z) to the start (17:07:24Z) the designer held the salt and could have
  derived the seeds;
- no real AUC was looked at before the freeze;
- the freeze was public before the draw (the times are those of local clocks);
- a failed run would have been published;
- the agents named here are all that were started.

A reader cannot run `reproduce`: it refuses another platform, and a system update on this machine ends it as well. A reader can recompute the results from
`F3_INPUTS/` and, with the published salt and the pinned versions, generate the worlds again.

## 10. Deviations and the post-run audit

- **The salt in a local transcript.** The program in which the designer's session runs stores a diff of the files that a command changes. When the salt commit
  was made (17:00:04Z), the raw salt entered that session's local transcript in this way. It stood in no message, and the transcript was given to nobody. The same
  machine already held `SALT.json`. Nothing shows that anyone else obtained the salt through the transcript. The run was started in the background, where no such diff is stored.
- **A process argument.** From 17:00:13Z to 17:03:34Z, before the run, the designer's search for stray copies of the salt ran with the salt as a command-line argument of a process on
  this machine. It was stopped and repeated without it. Nothing shows that another program read the arguments; no record excludes it.

### The post-run audit

A fresh agent of the Independent session (task `tesaron_v06_postrun`, agent `aa491816a5366f8a6`) audited the study in two parts. Part 1 covered the repository at the freeze commit without results, reviews,
certificates and freeze record; Part 2 covered the results, the records and a draft of this report. Its transcript confirms the order: `PART1.md` was finished before anything of Part 2 was opened. Its instructions, reports
and code are in `run/v06/postrun_audit/`.

- **The verdict stands.** The audit recomputed it with a third program: 2,284 values and objects of `RESULTS.json` without a difference, and 164 printed numbers of `REPORT.txt`, among them the further
  analyses that the PRR does not cover.
- **What the PRR does not cover:** all 1,473 seeds, the 30 split permutations and the bootstrap array follow from the published salt. The 30 worlds, generated again with the frozen code, equal the run's
  inputs; this shows determinism, not correctness. The truth map and the 1,800 class degrees were also recomputed with the audit's own code.
- **Provenance:** the four manifests verify; the commits after the freeze have the prescribed order and content; the published files, the salt and the receipt equal the records of the Independent
  session. The final hash of the published run log equals the one at receipt (4,329 bytes).
- **What it could not check:** when the commits were pushed, and the attested points of §9.
- **A departure from its rules:** during Part 1 the agent listed the names in the Independent session's task area. The list was cut before the folders of the v0.6 salt, receipt and PRR, and it opened none.

The designer recomputed B1 to B5 with a separate program (`run/v06/postrun_audit/designer_check.py`), which first reproduces every published AUC of the arms L and E. B1, B2 and B4 agree; the random permutations of
B3 give 0.656 there and 0.654 in the audit. The numbers of §7 are the designer's.

| Id | Severity | Finding | Action |
|---|---|---|---|
| A1, B2 | medium | H1 has almost no way to be "not supported" in these worlds: equal degrees and even inverted degrees pass the same test | §7, second point |
| A2, B3 | medium | Arm S keeps the learned order between the matched pairs, so 0.013 is not "learned against random" | §1, §5 and §7 |
| A3, B4 | medium | AUC_OR mixes positive claims (0.886) and negative ones (0.495); the reporting rates explain part of the first | §7, fourth point |
| B1 | high (a false sentence of the draft) | The draft said that the claims of the held-out quarter are scored; 41% of the scored claims are | §1 corrected, with the counts |
| A4 | low | F1 to F8 and the PRR take the class degrees as given | §8; the audit closed it for this run |
| A5 | low | None of F1 to F8 compares the step from d_s to the degree that is used | closed for this run by the PRR and the audit |
| A6 | low | The truth takes part in the validity rule of a world | §8; no world was rejected |
| A7 | low | An error in a descriptive analysis can end the run without a verdict | did not occur |
| A8 | low | The ≥ 5/≥ 5 sensitivity and the eligibility rule are nearly empty | §8 |
| A9 | low | The gate shows that the test can fail on synthetic labels, not that H1 can fail in these worlds | §7, second point |
| A10 | low | No sentence for a mean significantly below 0.50 | did not occur |
| B5 | low | The table of the highest-scored claims held means only | §5: full summary, the 3 worlds and the file |
| B6 | low | Records that the PREREG wants named were missing | §4, this section and `run/v06/records/` |
| B7 | low | The replaced limitation sentence kept a clause of the old one | §8 corrected; the source of the sentence in §5 is named |
| B8 | low | Three statements had no record where the draft pointed | §2, §4 and §9 |
| B9 | low | The deviation with the process argument had no time | dated above: before the run |
| B10 | low | "As in v0.5" compared two different measures | §7 reworded |
| B11 | low | The band criterion was summarized from the in-sample version only | §7 names the cross-fitted rows |

**Further records** in `run/v06/records/`: the release check of the salt, the notes to the receipt, the final hash of the run log and the log of `reproduce`.

## 11. Corrections after publication (2026-12-27)

After the publication GPT-6.3 Astra (OpenAI) read the result in two separate sessions: first only the pre-registered definitions and the numbers, then this report, the README and LIMITATIONS. The designer
chose what it was given, so this is no independent audit. It found no error in the verdict or in a number. It made ten findings about sentences that said more than the numbers show, and all ten led to a correction:

| Place | What was wrong |
|---|---|
| §7 and §8, H1 and the degrees | "whatever the degrees are" and "no test can fail": shown only for the assignments examined |
| §7, the size of t | t also grows with the size of the effect |
| §7, negative claims in OR | 0.495 is close to chance; it does not show that the scores hold no information |
| §7, the number of reporters | a possible reason, stated as a fact |
| §7 and README, the K0 diagnostic | it shows that opportunity can produce an advantage, not how much of the observed one |
| §5, arm S | it keeps the degrees of each pair, not a complete order between the pairs |
| §5, the highest-scored set in OR | described as the claims of one source, which was not checked |
| §7, the subset with 0.584 | it is the source-path-sensitive subset, not every claim that depends on the assignment |
| §10, the salt in the transcript | "nobody gained access" was stronger than the evidence |
| README, checks and held-out claims | the independent recomputation covers the numbers behind the verdict only, and most scored claims are not held out |

Added at the same time, from numbers already published: the OR part of the advantage over random assignment, the 0.477 of D with true reliabilities under the mask, and the share of D that is not held out
(all in §7). LIMITATIONS §5.2 and §5.8 were corrected in the same way. The text of the first publication is in commit `1dbdfaa`.
