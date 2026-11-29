# Pre-registration: Tesaron v0.5

**Status: DRAFT 2, not frozen.** Written 2026-11-29 after the density study (`7251222`); draft 2 after the stage-2 code.
The gate certificate and the blind reviews follow; the drafts and their changes are listed in §10.

- **Author:** Hazar Şimşek (theory and decisions). Design and draft: Claude (main session). Code: `kodlayici`
  (Sonnet 5.5). Blind review: fresh agents in a separate session ("Independent").
- **Structure:** follows the Truth_Gate `PREREG_TEMPLATE.md` (protocol v0.5.1), as v0.3 did.
- **Relation to earlier versions:** v0.2, v0.3 and v0.4 are closed, and their verdicts and readings stand. v0.5 is a
  new pre-registration with a new system change, new worlds, a new freeze and a new salt. No earlier file is changed.
- **Plan and system:** `prereg/v05/PLAN.md` (`f6fb78a`, written before any code); `SPEC.md` and `SPEC_v0.3.md`
  (unchanged); `SPEC_v0.5.md` (S-12 to S-15; `f85ae9e`).

## 1. Question

**Primary test, the only test with a verdict:**
- **T-2 (reading (b) of thesis A-7, ordering form):** in the system's output, statements of higher degree are, within a
  tolerance, not less often correct than statements of lower degree.
  - **The system** is the v0.3 system with one change (S-12): the source degrees are learned from consistency with the
    rules instead of being given as the true reliabilities.
  - **A statement and its degree** (S-14): a statement says T or F about an atom, and its degree is the highest α at
    which the unchanged decoder still makes it (k = 0, α ≥ 0.50). This equals the degree carried by min through the
    rules.
  - **The worlds** are the v0.3 worlds with one change (S-13): q_true and q_false scaled by m = 4, chosen by the
    truth-free density study S5.

**What v0.5 does not test:**
- Calibration (whether a statement of degree d is correct with rate d). The author chose the ordering form; no
  calibration arm exists (decision 2).
- Reading (a) of A-7 (T-1). It was answered in v0.2–v0.4. T-1 is not computed.
- G1–G7a. They check the v0.1 pipeline, which is unchanged. The one system change of v0.5 is checked by the fidelity
  controls F1–F5 (§6.1). This is the designer's choice; the reviewers may challenge it.

The run is labelled a **model test of a new hypothesis on new worlds**.

**The author's decisions, 2026-11-29** (wiki `kararlar.md`, callouts "Tesaron v0.5: …"):

| # | Question | Decision |
|---|---|---|
| 1 | Reopen the line? | test reading (b); the v0.2–v0.4 verdicts stand; (b) is a new hypothesis |
| 2 | Form of (b) | ordering; degrees carried with min; no calibration arm |
| 3 | Scope | a system that learns the source degrees from the data |
| 4 | Learning principle | consistency with the rules |
| 5 | Worlds | report density chosen blind (q_true, q_false × m; criterion without truth) |
| 6 | Rigour | full pre-registration, with a verdict |
| 7 | Statements tested | all statements; derived statements alone are reported without a verdict |

## 2. Known and prospective

| Part | Known or prospective | Why |
|---|---|---|
| v0.1–v0.3 code and results | known; public | v0.3: T-1 not demonstrated (21 of 35 defined). |
| **Study D** (v0.4, `prereg/v04/DIAGNOSIS_STUDY.json`) | known to the designer and the author; public | It read the crisp decoder's outcomes on v0.3's development worlds and, post hoc, on v0.3's test worlds. About nine in ten new false conclusions on T-1-failing steps rest on wrong relation reports admitted by the lower α; 81–91% of those facts are silent (uncontested). With the given degrees, lower-degree evidence is more often wrong. This favours (b) with given degrees. **(b) was formulated after this result.** |
| Pre-study P (v0.4, `prereg/v04/PRESTUDY.json`) | known; public | It read the correctness of facts on its own worlds (seeds 980000 and 980500 upward). Only about 22% of newly admitted wrong facts appear in a conflict after derivation, at the inconsistency cut. |
| A design fact (PLAN §0) | derived from the generator's parameters, not measured | In v0.3 worlds a relation report's degree is its source's reliability ρ. A source considers about as many true atoms as false ones (q_true and q_false; the ratio is the same at m = 4). So a single report of degree ρ is correct with probability ≈ ρ. With the given degrees, ordering therefore holds for observed relation statements by construction. This is why the reference arm (§3.4) has no verdict. |
| The plan, the spec, the code (`f6fb78a`, `f85ae9e`) | known | Written before any v0.5 number. Unit tests use hand-built correctness only; on real development worlds (930000–930002 at m = 3 and 5) they compute degrees, statements and decoder agreement, never correctness. |
| **Density study S5** (`prereg/v05/DENSITY_STUDY.json`, `7251222`) | known to the designer and the author | Truth-free (S-15; forbidden-key scan clean). On 100 development worlds per m (seeds 850000 + i, encoder 860000 + i), the median over worlds of the per-world median number of implicated reports per source is 1, 1.5, 2, 4, 5 and 6 for m = 1, 1.5, 2, 3, 4 and 5; the plan's rule chose m = 4. At m = 4: median 36 `D_derive` reports per source, 38 conflict atoms per world, 8 distinct source degrees on 77 of 100 worlds; T-2 defined on 100 of 100 worlds in both arms, a median of 350 statements per world and a smallest band of median 102 (minimum 53). The per-world medians have quartiles 3.6, 5 and 6.5: on about half of the worlds the estimator sees fewer than five implicated reports per source. |
| **No pilot** | a design decision | Before the freeze, nobody computes, reads, prints, stores or reports the correctness of a statement, a band error, a T-2 outcome or an estimator-versus-reliability comparison on any v0.5 world, development worlds included: not the designer, the coder, the reviewers, the gate (whose `plus` world uses synthetic correctness, §6.3), the development runner or the smoke test. T-2's outcome is prospective for everyone. Band sizes and definedness are design quantities. |
| Everything on test worlds | prospective | their seeds need a salt drawn only after the freeze commit is public (§7) |

**Factors that bear on T-2, known before the run.** These are expectations from the design, listed in both directions;
the designer has no pilot rate.
- **Toward HOLDS:**
  - A single report is correct with probability ≈ its source's reliability. A wrong report is more likely than a correct
    one to meet an opposing report or a derived contradiction.
  - Agreement protects. At m = 4 a true base fact is expected to be reported by about 3.4 sources in `D_derive`
    (8 × 0.75 × 0.56), so a correct report is usually backed and never blamed. A wrong report on such a fact is usually
    alone on its side, so it is blamed when it conflicts. A false atom is almost never reported twice (8 × 0.03 × 0.56 ≈
    0.13 sources).
  - Class typicalities are ordered by construction: the overlap entities' partner atoms, which are world-false, have low
    typicality.
- **Toward FAILS:**
  - Few implicated reports on many worlds (quartiles above), and tied source degrees on 23 of 100 development worlds.
  - A strong source is blamed whenever its single report collides with a weak source's wrong one.
  - The scale of d_s (a Laplace rate) and the scale of typicalities are pooled into one set of bands, and min mixes
    them in derived statements.
  - Min overstates the confidence of statements derived from several premises.
  - Sampling noise: with about 100 statements per band, the difference of two band errors has a standard error near
    0.05, the size of the tolerance. Where the error is nearly flat across bands, a world fails often.
- **Resolution:** with at least 20 statements per band, one statement moves a band's error by at most 1/20, the
  tolerance.

**Expected verdict.** The report prints this text next to the T-2 verdict:

> Expected verdict: none. No pilot was run on v0.5 worlds before the freeze (PREREG v0.5 §2). Known factors point both
> ways (PREREG v0.5 §2). Study D favoured (b) with given degrees, which the reference arm tests without a verdict; (b)
> was formulated after that result. Whether the system can learn its own degrees from rule conflicts is the open part.
> v0.5 changes the system, the worlds and the test together (PREREG v0.5 §10), so an outcome cannot be attributed to
> one of them alone.

**The tautology question.**
- **T-2 is not decided by definition.**
  - The estimator never sees the truth or the reliabilities (S-12, S-15).
  - Correctness is judged against the world.
  - Class statements carry typicalities that the estimator does not touch; the relation-only arm isolates what it
    changes.
- **The reference arm is close to tautological** for observed relation statements (above). That is why it has no verdict.

## 3. Criteria

### 3.1 Shared definitions

- **Worlds:** S-13 at m = 4; validity as in v0.3 (D5: PCM usable and |H| ≥ 10).
- **The learned system:** the encoding with the support of S-12. **The given system:** v0.3's encoding, whose support
  is the true reliabilities.
- **Initial facts, survival degree, statement, derived statement:** S-14. Only facts with degree ≥ 0.50 take part.
- **Correctness:** a statement is correct iff its value equals W(atom), the world's truth (SPEC §3).
- **Population of a world:** all its statements. n_w is their number.
- **Bands:**
  - For a statement of degree x, u = (2L + E) / (2 n_w), an exact fraction. L counts the statements of degree < x and E
    those of degree = x, compared as IEEE doubles.
  - The band is 0 if u < 1/3, 1 if 1/3 ≤ u < 2/3, and 2 otherwise.
  - Ties stay in one band, and the bands are invariant under any strictly increasing transformation of all degrees.
- **Band error:** e_b = (wrong statements in band b) / (statements in band b), an exact fraction.

### 3.2 T-2 in a world

| Outcome | Rule |
|---|---|
| UNDEFINED | some band holds fewer than 20 statements |
| HOLDS | defined, and e₁ ≤ e₀ + 1/20 and e₂ ≤ e₁ + 1/20 (exact) |
| FAILS | defined, and not HOLDS |

Band 2 holds the highest degrees.

### 3.3 From worlds to the verdict

- **T-2 HOLDS** if the one-sided 95% Wilson lower bound of the HOLDS share among defined worlds is ≥ 0.80
  (z = 1.6448536269514722) and at least 16 worlds are defined.
  - Otherwise it FAILS; with fewer than 16 defined worlds the verdict is "insufficient worlds".
  - What a HOLDS means: the per-world rate is at least 0.80, at approximately one-sided 95% confidence. The Wilson score
    bound is not an exact test: at r = 0.80 and 50 defined worlds, the chance of a HOLDS is 0.048.
  - What a FAILS means: the rate was not shown to be at least 0.80. It does not show that the rate is below 0.80.
  - With 50 defined worlds the rule needs 45 HOLDS.
- **UNDEFINED worlds** never count as HOLDS. They are excluded from the share, and their number is reported.
- **Multiplicity:** T-2 is the only test, at one-sided 5%. The arms of §3.4 have no verdict.

### 3.4 Arms without a verdict

Each is computed on the same 50 test worlds and reported with its counts and Wilson bound.

| Arm | What changes |
|---|---|
| R, reference | the given system (true reliabilities as support) instead of the learned one |
| D, derived only | the population is the derived statements (S-14) |
| L, relation only | the population is the statements on relation atoms |
| B2, B5 | two or five bands (u-thresholds at 1/2, or at 1/5, 2/5, 3/5, 4/5), each band ≥ 20, adjacent comparisons with tolerance 1/20 |
| Z, no tolerance | e₁ ≤ e₀ and e₂ ≤ e₁ |
| C, no class anchors | the estimator without class facts (F = report facts only) |
| U, undefined as FAILS | the share over all 50 worlds |

D, L, B2, B5 and Z are computed for both the learned and the given system; C for the learned system only.

**Pooled error per band:** over all test worlds, for the learned and the given system.

**Estimator quality,** printed after the verdict:
- Per world, the Spearman correlation between the 8 learned d_s and the 8 true reliabilities, with average ranks for
  ties. It is undefined if all d_s are equal.
- Reported: its median over the defined values, the number of worlds where it is positive, and the number where it is
  undefined.

## 4. Verdict mapping

There is one verdict: HOLDS, FAILS or "insufficient worlds". The report gives the per-world counts (HOLDS / FAILS /
UNDEFINED) and a table of the arms.

Fixed wording:
- **HOLDS:** "T-2 holds on at least 80% of worlds (one-sided Wilson bound, approximately 95%): in the system's output,
  statements of higher degree are not less often correct than statements of lower degree (three degree bands, tolerance
  1/20), with source degrees learned from consistency with the rules. <n_holds> of <n_defined> defined worlds hold (Wilson
  lower bound <b>, threshold 0.80); <n_undefined> undefined."
- **FAILS:** "T-2 is not demonstrated: <n_holds> of <n_defined> defined worlds hold (Wilson lower bound <b>, threshold
  0.80); this does not show that the per-world rate is below 0.80; <n_undefined> undefined; the first failing world is
  <seed>." The first failing world is the FAILS world with the smallest draw index.
- **Insufficient worlds:** "T-2: insufficient worlds (<n_defined> defined, 16 required); no verdict."
- **Additional sentences,** printed in this order with every verdict:
  - "With the given degrees (true reliabilities; reference arm, no verdict), <h> of <d> defined worlds hold (Wilson lower
    bound <b>)."
  - "The degree-reversal twin held on <n> of the <d> worlds where T-2 is defined; T-2 and the twin both held on <m> of
    them." If m > 0 and the verdict is HOLDS, the verdict is qualified: "the detector did not separate on <m> worlds".
  - "Learned source degrees against true reliabilities (descriptive, computed after the verdict): median Spearman
    correlation <r> over <k> worlds where it is defined; positive on <p> of them."

**What the outcomes would mean** (PLAN §8; printed in the report's interpretation section):

| T-2 (learned) | R (given) | Meaning |
|---|---|---|
| HOLDS | holds | With source degrees learned from rule consistency, the system's more confident statements are not less accurate than its less confident ones, in these denser synthetic worlds. Supports (b) in the ordering form. |
| not demonstrated | holds | Ordering holds when the degrees are given, as constructed, but the system cannot learn them from rule conflicts here. (b) is not demonstrated for a system that must find its own confidence. |
| not demonstrated | fails | Ordering fails even with the given degrees. Propagation by min, or pooling typicalities with source degrees, breaks it, or the test is too strict. The arms say which. |
| HOLDS | fails | Learned degrees order better than true reliabilities: unexpected; reported and examined, not explained away. |

"R holds" means R's Wilson lower bound is ≥ 0.80 with at least 16 defined worlds, the same rule as T-2, without a
verdict.

The expected-verdict paragraph of §2 is printed next to the verdict. The limitation sentence is printed next to the
verdict and in the limitations section:

> These results come from synthetic worlds generated by code written by the same model family that designed and coded
> the system. The decoder was given the true rules. They say nothing about natural-language input or about calibration.

## 5. Interpretations

| No. | Interpretation | Opposite reading | Can it change the verdict? | Sensitivity arm |
|---|---|---|---|---|
| I-1 | (b) in the ordering form (decision 2) | calibration: accuracy ≥ degree | it changes what is tested | none (author decision) |
| I-2 | all statements (decision 7) | derived statements only | yes | D |
| I-3 | the estimator's effect shows in all statements | only relation statements carry it | yes | L |
| I-4 | three bands | two or five bands | yes | B2, B5 |
| I-5 | tolerance 1/20 (T-1's δ) | no tolerance | yes | Z |
| I-6 | class facts anchor the estimator (α_e = 0.7, A-3) | report facts only | yes | C |
| I-7 | UNDEFINED excluded from the share | UNDEFINED as FAILS | yes | U |
| I-8 | learned degrees | given degrees | it changes the system | R |
| I-9 | m = 4 by the density rule | another m | yes | none (a different m is a different world set; the rule was fixed before the study) |

## 6. Controls

### 6.1 Fidelity controls

Independent implementations of the paths that decide the verdict. The code in `audit/v05/indep/` does not import
`tesaron.decoder`, `tesaron.encoder` or `tesaron.belnap`; it may use `audit/indep/` (v0.3's brute-force closure and PCM
loop).

| Id | What is compared | Independent implementation | Pass rule |
|---|---|---|---|
| F1 | the estimator's n_s, c_s and d_s per source, and the implicated row ids | the brute-force definition of S-12 (one closure per singly supplied report, no cone) over the brute-force closure | exactly equal, on every test world |
| F2 | the survival map, the statements (atom, value, degree, derived flag) and the bands, for the learned and the given system | the max–min fixpoint over the brute-force closure, and the statement and band rules written again | exactly equal, on every test world |
| F3 | d_s, the statements, the bands, the band errors, every per-world outcome of T-2 and of every arm, the Spearman values and the verdict table | after the run, a recomputation by a fresh agent in the Independent session, from frozen instructions (`audit/v05/f3/INSTRUCTIONS_F3.md`) and a frozen output schema. Its inputs are the world truth of the vocabulary atoms, the rules, the entities, the `D_derive` report rows, the class units (μ⁺, status), the given support, the floor 0.50 and this file. The frozen script `audit/v05/f3/compare.py` compares every field exactly, except the Spearman values (absolute tolerance 1e-9). | 0 disagreements; resolution as in v0.3 (below) |
| F4 | the encoding with the learned support: PCM fit, class units, relation units (μ⁺, μ⁻ = max of d_s over the reporting sources), interface facts at 0.50 | v0.3's independent PCM loop and unit recomputation, with the support taken from the estimator instead of the world | centers and class μ⁺ equal to 1e-12, everything else exactly, on every test world |
| F5 | decoder agreement: for each grid α (0.95, …, 0.50) and k = 0, the unchanged decoder's verdict on every vocabulary atom | Belnap.from_channels(s⁺ ≥ α, s⁻ ≥ α) from the survival map | equal for every atom and α, both systems, on every test world |

F1, F2, F4 and F5 run before any correctness is computed. A disagreement stops the run with no verdict.

**Not covered by an independent implementation:**
- seed derivation, world generation and validity, which the post-run audit recomputes;
- the row selection and split (SPEC §5, steps 1–2), taken from the system;
- the wording of the fixed sentences, which the post-run audit reads against §4.

**Resolution of an F3 disagreement** (as in v0.3). The field-to-test map of `audit/v05/f3/compare.py` names the affected
outcome: every field that feeds T-2 maps to T-2, NT2's fields included (they feed the qualifier of a HOLDS); the arm,
pooled and Spearman fields map to "none". A second fresh agent recomputes the
disagreeing worlds.
- If it agrees with the run, the first agent erred and the verdict stands.
- If it agrees with the first agent, the run's code is taken to be wrong, and T-2 gets no verdict in this version.
- Any other outcome also means no verdict.

### 6.2 Detector control: the degree-reversal twin

| Id | Test | How it violates the claim | Expected per-world outcome |
|---|---|---|---|
| NT2 | T-2 | every statement's degree x is replaced by 1 − x before banding; the bands reverse, the correctness flags stay | FAILS on most worlds if the real ordering is clear; HOLDS where the error is flat across bands |

On every test world NT2 is run next to the system. It is a diagnostic, not a world filter. The number of worlds where
both T-2 and NT2 hold is reported, and a HOLDS verdict is qualified by it (§4).

### 6.3 Layer 1: the gate (Truth_Gate v0.5.1)

- **One study file,** `audit/v05/gate/t2_study.py` (helpers in `audit/v05/gate/common.py`), on development worlds (930000 upward, m = 4; degrees and bands only). The
  judge is the same function as in Layer 2, with arrays collected and judged separately.
- **The `plus` world** has the real band structure of a development world and synthetic correctness: a statement is
  wrong iff its u < 0.15. Errors then fall in band 0 only, so T-2 holds by construction. No real correctness is
  computed ("no pilot", §2).
- **The `minus` world** is `plus` with NT2.
- **The control** worsens `plus`: every statement of the top band is made wrong with probability 1/2.
- **Malformed input is not judged:** the judge returns FAILS when a degree lies outside (0, 1] or a flag is not 0 or 1,
  as v0.3's judges treat malformed data. Without this rule the gate's noise probe found T-2 not falsifiable: on
  synthetic random correctness inside the domain, a world HOLDS with probability about 0.65 (bands of about 100
  statements, tolerance 1/20). T-2's power to reject a flat error profile lies in the aggregate rule (§3.3), not in a
  single world. This figure comes from synthetic flags, not from any real world.
- **The driver:** `py -m audit.v05.gate.certify t2` (and `--verify`), as in v0.3, from the `kapi-oss` checkout at
  `v0.5.1`. The certificate must be FALSIFIABLE. Budget: 100 samples.
- **Just before the freeze:** `certify t2 --verify`; `audit/v05/gate/GATE_TOOL.json` records the output, the kapi-oss
  commit and the SHA-256 of every file in `audit/` and `tesaron/`.
- **Pre-freeze check:** `audit/v05/runner/prefreeze_check.py` refuses the freeze unless:
  - the GATE_TOOL hashes equal the current files and the certificate is FALSIFIABLE with `verify_exit` 0;
  - the files the freeze verifier would hash are exactly the git-tracked files under the manifest paths, and equal
    their staged blobs;
  - the third line of this file and of `SPEC_v0.5.md` is the frozen status line of §8, step 6, and neither "not frozen"
    (in any case) nor "DRAFT" (in capitals) occurs in their first 12 lines;
  - the density study reproduces with the tree to be frozen: its JSON equals the committed one apart from
    `runtime_seconds`, every `seconds` and every `median_seconds_per_world`;
  - the v0.2 and v0.3 manifests still verify.
- **Line endings:** LF everywhere; the freeze is verified in a fresh clone before the push.

## 7. Worlds, N and tolerances

| Item | Value | Why |
|---|---|---|
| Worlds | S-13 at m = 4 (q_true 0.75, q_false 0.03) | density study S5 (§2) |
| Degree floor | 0.50 | the lowest α of the v0.3 grid (D3) |
| Bands | 3, by midrank thirds | the smallest number for which ordering is more than one comparison (PLAN §5) |
| Minimum band size | 20 | one statement moves a band's error by at most the tolerance |
| Tolerance | 1/20 | T-1's δ (author decision, v0.2) |
| Aggregate | Wilson one-sided 95% lower bound ≥ 0.80; at least 16 defined worlds | T-1's rule |
| World validity | D5, as in v0.3 | |
| Replacement | an invalid world is replaced by the next draw index; at most 200 draws, otherwise the run stops with no verdict | v0.3; at m = 4, 100 of 100 development draws were valid |
| Test worlds | 50 valid worlds | v0.3's N (author, 2026-11-23); power below |
| Seeds | v0.3's formula with v0.5's core hash and salt; roles `world-test` and `enc-test`; i the draw index | the salt is 32 random bytes drawn by the Independent session after the freeze commit is public; the range (≥ 1 000 000) is disjoint from every development range |
| Versions | Python 3.14.2, NumPy 2.4.1 | the runner refuses others and records the platform and a canonical hash of each world and encoding |

**Power of T-2.**
- At m = 4, T-2 was defined on 100 of 100 development worlds in both systems, so 50 defined test worlds are expected,
  and the rule then needs 45 HOLDS.
- P(HOLDS | r) at 50 defined worlds is 0.96 at r = 0.95, 0.62 at 0.90, 0.22 at 0.85 and 0.048 at 0.80. The last is the
  chance of a HOLDS at the threshold.
- N may be raised before the freeze, never after.

## 8. Run plan

1. ~~Plan, spec, stage-1 code, density study~~ (`f6fb78a`, `f85ae9e`, `7251222`).
2. **Stage-2 code (`kodlayici`), in subpackages** (so that the stage-1 files whose hashes the density study records stay
   unchanged): the runner `audit/v05/runner/run_v05.py`, `audit/v05/indep/` (F1, F2, F4), F5, NT2, the
   arms, the F3 materials (instructions, schema, compare script), the gate study and driver, the pre-freeze check, the
   freeze and clone-verify tools, and tests. No earlier file is changed.
3. **Smoke test** on development worlds (930000 upward, m = 4): F1, F2, F4 and F5, definedness of T-2 and of every arm.
   It prints only definedness, pass or fail of each control, and timing. No correctness is computed: the runner's
   development mode has no code path to the truth.
4. **Gate certificate** (§6.3).
5. **Blind review 1** in the Independent session, of this text, `SPEC_v0.5.md`, the plan and the code. Findings are
   handled with the repair loop and recorded in §10. Then **blind review 2** (decision 6), on the repaired draft.
6. **Just before the freeze:**
   - this file's status block is replaced by: "**Status: FROZEN.** The manifest is `prereg/v05/FREEZE_v0.5.json`; the
     freeze commit, its date and the core hash are in `prereg/v05/FREEZE_RECORD.md`. The drafts and their changes are
     listed in §10.";
   - the third line of `SPEC_v0.5.md` is replaced by: "**Status: FROZEN** with `prereg/PREREG_v0.5.md`, by the
     manifest `prereg/v05/FREEZE_v0.5.json`; see `prereg/v05/FREEZE_RECORD.md`.";
   - `certify t2 --verify` is run and GATE_TOOL.json written;
   - the full test suite runs on the tree to be frozen and must pass;
   - the pre-freeze check is run.
7. **The author's approval, then the freeze:**
   - the manifest is written and verified with coverage from a tree whose frozen files are all tracked;
   - the freeze record (date, core hash, freeze commit, platform string of the run machine, sign-off) goes into
     `prereg/v05/FREEZE_RECORD.md`, outside the manifest;
   - the freeze is committed and verified in a fresh clone (v0.2, v0.3 and v0.5 manifests). Only then is it pushed,
     with the author's OK. Exactly one commit ever touches the manifest.
8. **The salt:**
   - the Independent session is given the id of the pushed freeze commit and the core hash. It draws 32 random bytes and
     records them with the commit id and the core hash in its own folder;
   - the designer writes them to `run/v05/SALT.json` and commits and pushes it (author's OK).
9. **Test.** After `git fetch origin`, the runner refuses unless:
   - the manifest verifies;
   - exactly one commit touches the manifest; it is the freeze commit and on `origin/main`;
   - the frozen files are tracked, unmodified and identical to the freeze commit;
   - exactly one commit touches `run/v05/SALT.json`; it is a strict descendant of the freeze commit and on
     `origin/main`, and the file's core hash equals the manifest's.

   The runner then generates and validates the 50 test worlds and runs F1, F2, F4 and F5 on all of them; it stops with
   no verdict on any disagreement. Only then does it compute correctness, T-2, NT2, the arms and the estimator quality.
   It holds everything in memory and writes only at the end, so a crash leaves no outcome on disk.
10. **Stop, crash and rerun.**
    - A stop or a crash ends the run with no verdict. A code change after that is a new version, with a new freeze and
      a new salt.
    - The first complete run is the result; it is committed and pushed at once (author's OK).
    - `py -m audit.v05.runner.run_v05 reproduce`, in a fresh clone of the result commit on the machine named in the freeze
      record, repeats the test into `run/v05_repro/` and must reproduce `VERDICTS.json` byte for byte.
11. **F3** and the **blind post-run audit** (two parts, the order checked in the transcript; provenance in a fresh
    public clone), both in the Independent session.
12. **Report** the pre-registered verdict with the fixed wording, the expected-verdict paragraph, the arms and the
    limitation sentence.

## 9. Freeze

- **Files in the manifest:**
  - this file, `SPEC.md`, `SPEC_v0.3.md` and `SPEC_v0.5.md`;
  - `prereg/v05/PLAN.md`;
  - `tesaron/**` and `audit/**`;
  - the `.json` files directly in `prereg/v05/`, except the manifest: the density study;
  - `pyproject.toml` and `tests/**`.
- **Outside the manifest:**
  - `README.md`, `LICENSE`, `.gitattributes` and `.gitignore`;
  - the freeze record;
  - `prereg/v05/reviews/`, published with the freeze commit;
  - `run/`;
  - the records of v0.2, v0.3 and v0.4.
- **Manifest:** `prereg/v05/FREEZE_v0.5.json`, in the format and with the algorithm of v0.2's `audit/freeze.py` (by
  import).
- The v0.2 and v0.3 manifests still verify after v0.5's freeze; the pre-freeze check confirms it.

## 10. Changes from v0.3, and drafts

| Change | Source |
|---|---|
| The primary test is T-2 (reading (b), ordering form); T-1, G1–G7a and G8 are not run | decisions 1, 2, 7; designer (G1–G7a, §1) |
| Source degrees learned from rule consistency (S-12) | decisions 3, 4 |
| Worlds with q_true and q_false × 4 (S-13) | decision 5; density study S5 |
| No calibration set and no τ | T-2 needs no bounds |
| Full pre-registration | decision 6 |

| Draft | Date | Change |
|---|---|---|
| 1 | 2026-11-29 | first draft, after the density study |
| 2 | 2026-11-29 | after the stage-2 code: file paths moved into subpackages (§6, §8); §4's twin sentence and qualifier now count the worlds where T-2 and the twin both hold, as §6.2 and v0.3 do (draft 1 was inconsistent); §6.3 records the judge's rule for malformed input and the control; §6.1 maps NT2's fields to T-2 and states the Spearman tolerance |
