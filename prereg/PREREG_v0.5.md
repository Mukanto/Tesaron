# Pre-registration: Tesaron v0.5

**Status: FROZEN.** The manifest is `prereg/v05/FREEZE_v0.5.json`; the freeze commit, its date and the core hash are in `prereg/v05/FREEZE_RECORD.md`. The drafts and their changes are listed in §10.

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
  - **What a HOLDS says** (decision 8): the system's confidence does not conflict with its accuracy. It does not say
    why, and it does not say that the two go together beyond that (§2, "The tautology question").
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
- Whether the learned degrees are the cause of the ordering. Arm S describes it without a verdict (decision 8).
- Reading (a) of A-7 (T-1). It was answered in v0.2–v0.4. T-1 is not computed.
- G1–G7a. They check the v0.1 pipeline, which is unchanged. The one system change of v0.5 is checked by the fidelity
  controls F1–F5 (§6.1). This is the designer's choice.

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
| 8 | What a HOLDS shows (after blind review 1, R1-1) | "The verdict comes from T-2. A HOLDS shows that the system's confidence does not conflict with its accuracy." |

## 2. Known and prospective

| Part | Known or prospective | Why |
|---|---|---|
| v0.1–v0.3 code and results | known; public | v0.3: T-1 not demonstrated (21 of 35 defined). |
| **Study D** (v0.4, `prereg/v04/DIAGNOSIS_STUDY.json`) | known to the designer and the author; public | It read the crisp decoder's outcomes on v0.3's development worlds and, post hoc, on v0.3's test worlds. About nine in ten new false conclusions on T-1-failing steps rest on wrong relation reports admitted by the lower α; 81–91% of those facts are silent (uncontested). With the given degrees, lower-degree evidence is more often wrong. This favours (b) with given degrees. **(b) was formulated after this result.** |
| Pre-study P (v0.4, `prereg/v04/PRESTUDY.json`) | known; public | It read the correctness of facts on its own worlds (seeds 980000 and 980500 upward). P-R1: only 0.215 of newly admitted wrong facts take part in a conflict after derivation. P-R4: the inconsistency cut removed about two correct facts for every wrong one. v0.4 concluded that a decoder that detects wrong evidence through conflicts sees about a fifth of it. |
| A design fact (PLAN §0) | derived from the generator's parameters, not measured | In v0.3 worlds a relation report's degree is its source's reliability ρ. A source considers about as many true atoms as false ones (q_true and q_false; the ratio is the same at m = 4). So a single report of degree ρ is correct with probability ≈ ρ. With the given degrees, ordering therefore holds for observed relation statements by construction. This is why the reference arm (§3.4) has no verdict. |
| The plan, the spec, the code (`f6fb78a`, `f85ae9e`, `0cf7106` and later) | known | Written before any v0.5 test number. Stage-1 tests compute degrees, statements and decoder agreement on development worlds (930000–930002 at m = 3 and 5), never correctness. Stage-2 tests run the whole test step end to end on development worlds at m = 4 with a synthetic truth function; since draft 3 also with a synthetic given support (below). |
| **Development worlds** | known | The smoke test, the gate study and the tests use development seeds 930000 upward (encoder seed + 10000), which are v0.3's development seeds. The report density enters only the report draws, which come after the rules, the base facts and the features, so these worlds have the same rules, truth, classes and features as the v0.3 development worlds whose facts study D read; only their reports differ. No correctness is computed on them in v0.5. The density study (850000 upward) and the test worlds (salted) reuse no earlier seed. |
| **Density study S5** (`prereg/v05/DENSITY_STUDY.json`, `7251222`) | known to the designer and the author | Truth-free (S-15; forbidden-key scan clean). On 100 development worlds per m (seeds 850000 + i, encoder 860000 + i), the median over worlds of the per-world median number of implicated reports per source is 1, 1.5, 2, 4, 5 and 6 for m = 1, 1.5, 2, 3, 4 and 5; the plan's rule chose m = 4. At m = 4: median 36 `D_derive` reports per source, 38 conflict atoms per world, 8 distinct source degrees on 77 of 100 worlds; T-2 defined on 100 of 100 worlds in both systems; a median of 350 statements per world; a smallest band of median 102 (minimum 53) in the learned system and 98.5 (minimum 64) in the given system. The per-world medians have quartiles 3.6, 5 and 6.5: on 44 of the 100 worlds the estimator sees fewer than five implicated reports per source. |
| **No pilot** | a design decision | Before the freeze, nobody computes, reads, prints, stores or reports the correctness of a statement, a band error, or a T-2, arm, twin or benchmark outcome on any v0.5 world, development worlds included: not the designer, the coder, the reviewers, the gate (whose worlds use synthetic correctness, §6.3), the development runner or the smoke test. T-2's outcome is prospective for everyone. Band sizes, definedness and the estimator's counts are design quantities. **One exception, found by blind review 1 (R1-4):** before draft 3, the end-to-end tests on development worlds 930000 and 930001 computed the Spearman correlation between the learned d_s and the true reliabilities and wrote it to temporary files that were deleted at exit. Nobody opened them: the designer's and the reviewer's suite runs printed only test summaries, and the coder's transcript shows only hand-built values. Since draft 3 the end-to-end fixtures use a synthetic given support, and a guarded run fails if it reads a world's reliabilities (directly or through its parameters) or its truth after validity. |
| Everything on test worlds | prospective | their seeds need a salt drawn only after the freeze commit is public (§7) |

**Factors that bear on T-2, known before the run.** These are expectations from the design, listed in both directions;
the designer has no pilot rate.
- **Toward HOLDS, without any learning** (blind review 1, R1-1; its figures are truth-free, on development worlds
  930000–930019 at m = 4):
  - **The max over agreeing reporters.** A relation statement's degree is the largest degree among its reporting
    sources (A-2). A true base fact is expected to have about 3.4 reporters in `D_derive` (8 × 0.75 × 0.56), a false
    atom about 0.13 (8 × 0.03 × 0.56). With any distinct source degrees, more reporters give a higher maximum, so degree
    rises with agreement, and agreement marks truth. The rank correlation between a statement's degree and the number
    of reports on its side was 0.43 with the learned d_s and 0.41 with the same values permuted among the sources.
  - **The min over premises.** About half of the statements are derived (median 151 of 330). A conclusion from more
    premises gets a lower degree whatever the source degrees are, and it has more chances to rest on a wrong premise.
  - **Class typicalities** are ordered by construction (the overlap entities' partner atoms, which are world-false, have
    low typicality), and the estimator does not touch them.
- **Toward HOLDS, through learning:**
  - A single report is correct with probability ≈ its source's reliability. A wrong report is more likely than a correct
    one to meet an opposing report or a derived contradiction.
  - Agreement protects: a correct report on a true base fact is usually backed by another report, so it is never
    blamed; a wrong report on such a fact is usually alone on its side, so it is blamed when it conflicts.
  - **In-sample blame** (R1-2): the same reports set the source degrees and are then scored. A conflict needs a wrong
    premise, so implicated reports are enriched in wrong ones, and each lowers its own source's degree and with it its
    own statement. A median of 15.5 observed statements per development world (about 4% of all statements) have an
    implicated report on their own side. Arm O removes each report's own blame, conservatively (§3.4).
- **Toward FAILS:**
  - P-R1 and P-R4 (above): conflicts expose only about a fifth of the wrong evidence.
  - Few implicated reports on many worlds (quartiles above), and tied source degrees on 23 of 100 development worlds.
  - A strong source is blamed whenever its single report collides with a weak source's wrong one.
  - The scale of d_s (a Laplace rate) and the scale of typicalities are pooled into one set of bands, and min mixes
    them in derived statements.
  - Min overstates the confidence of statements derived from several premises.
- **A flat error profile** (R1-3). A world whose error is the same in every band satisfies T-2, as the meaning of a
  HOLDS says (decision 8). Whether sampling noise then makes it fail depends on the base error rate p. With the density
  study's band sizes and synthetic flags wrong with probability p independently of degree (blind review 1), the
  per-world HOLDS rate r and the chance that the aggregate HOLDS at 50 defined worlds are: p = 0.02: r 0.99, P 1.00;
  0.05: 0.93, 0.86; 0.08: 0.85, 0.19; 0.10: 0.80, 0.04; 0.15: 0.74, 0.004. So at a low base error T-2 is expected to
  hold even if the degrees carry no information. The flat-profile benchmark (§3.4) reports whether the observed ordering
  goes beyond a flat profile.
- **Resolution:** with at least 20 statements per band, one statement moves a band's error by at most 1/20, the
  tolerance.

**Expected verdict.** The report prints this text next to the T-2 verdict:

> Expected verdict: none. No pilot was run on v0.5 worlds before the freeze (PREREG v0.5 §2). Known factors point both
> ways (PREREG v0.5 §2). Study D favoured (b) with given degrees, which the reference arm tests without a verdict; (b)
> was formulated after that result. A HOLDS says that the system's confidence does not conflict with its accuracy; it
> does not say why. The architecture alone (the max over agreeing reporters, the min over premises, class typicalities)
> can order correctness whatever the learned degrees are, and at a low base error a flat error profile also holds. Arm
> S and the flat-profile benchmark describe this without a verdict. v0.5 changes the system, the worlds and the
> test together (PREREG v0.5 §10); arm M1 separates the change of worlds.

**The tautology question.**
- **T-2 is not decided by definition:** correctness is judged against the world, and the estimator never sees the truth
  or the reliabilities (S-12, S-15).
- **T-2 is partly decided by the architecture:** the three mechanisms above order correctness for any assignment of
  degrees to sources, and a flat error profile satisfies the claim. This is why a HOLDS is read as "does not conflict"
  (decision 8), and why arm S and the flat-profile benchmark are reported next to it.
- **The reference arm is close to tautological** for observed relation statements (the design fact above). That is why
  it has no verdict.

## 3. Criteria

### 3.1 Shared definitions

- **Worlds:** S-13 at m = 4; validity as in v0.3 (D5: PCM usable and |H| ≥ 10).
- **The learned system:** the encoding with the support of S-12. **The given system:** v0.3's encoding, whose support
  is the true reliabilities.
- **Initial facts, survival degree, statement, derived statement:** S-14. Only facts with degree ≥ 0.50 take part.
  - **Contested statements:** when both channels of an atom survive, its statement takes the higher channel's degree,
    whatever the lower one is.
  - **Ties:** an atom with s⁺ = s⁻ > 0 has no statement. The numbers of contested statements and of atoms lost to ties
    are reported per system (truth-free).
- **Correctness:** a statement is correct iff its value equals W(atom), the world's truth (SPEC §3).
- **Population of a world:** all its statements. n_w is their number.
- **Bands:**
  - For a statement of degree x, u = (2L + E) / (2 n_w), an exact fraction. L counts the statements of the population
    of degree < x and E those of degree = x, compared as IEEE doubles.
  - The band is 0 if u < 1/3, 1 if 1/3 ≤ u < 2/3, and 2 otherwise. For B bands it is the k with k/B ≤ u < (k + 1)/B.
  - Ties stay in one band, and the bands are invariant under any strictly increasing transformation of all degrees.
  - In an arm that changes the population (D, L), the bands are computed within that population.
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
  - What a HOLDS means statistically: the per-world rate is at least 0.80, at approximately one-sided 95% confidence.
    The Wilson score bound is not an exact test: at r = 0.80 and 50 defined worlds, the chance of a HOLDS is 0.048.
  - What a HOLDS says about (b): the system's confidence does not conflict with its accuracy (decision 8).
  - What a FAILS means: the rate was not shown to be at least 0.80. It does not show that the rate is below 0.80.
  - With 50 defined worlds the rule needs 45 HOLDS.
- **UNDEFINED worlds** never count as HOLDS. They are excluded from the share, and their number is reported.
- **Multiplicity:** T-2 is the only test, at one-sided 5%. The arms of §3.4 have no verdict.
- **The functions that carry the verdict** are `audit.v05.runner.arms.band_outcome` (per world),
  `audit.v05.runner.arms.wilson_row` and `audit.v05.runner.report.verdict_of`. The stage-1 helper `audit.v05.t2.aggregate`
  is not used by the runner and has no 16-world minimum.

### 3.4 Arms and descriptive quantities, without a verdict

Each arm is computed on the same 50 test worlds and reported with its counts and Wilson bound, unless said otherwise.

| Arm | What changes |
|---|---|
| R, reference | the given system (true reliabilities as support) instead of the learned one |
| D, derived only | the population is the derived statements (S-14) |
| L, relation only | the population is the statements on relation atoms |
| B2, B5 | two or five bands, each ≥ 20, adjacent comparisons with tolerance 1/20 |
| Z, no tolerance | e₁ ≤ e₀ and e₂ ≤ e₁ |
| C, no class anchors | the estimator without class facts (F = report facts only) |
| U, undefined as FAILS | the share over all 50 worlds |
| S, shuffled degrees | the 8 learned d_s permuted among the 8 sources, K = 20 permutations per world (below) |
| O, own blame removed | report r of source s gets the degree (n_s − c_s + [r implicated]) / (n_s + 1), that is S-12 with r left out of its source's counts (leave one out); a relation unit's μ⁺ and μ⁻ are the largest of these per-report degrees on that polarity. Within a source an implicated report then ranks 1/(n_s + 1) above the source's other reports, so the arm errs toward FAILS: its reading is "the ordering survives with each report's own blame removed, conservatively" |
| M1, density 1 | the same test seeds at m = 1 (the same rules, truth, classes and features, fewer reports), learned and given systems; a world invalid at m = 1 is UNDEFINED in this arm |

D, L, B2, B5 and Z are computed for both the learned and the given system; C, S and O for the learned system.

An arm with equal source degrees was considered and dropped before the freeze: with every source at one degree,
almost all relation statements share a single degree and fall into one band, so the arm was undefined on all 10
development worlds of the smoke test (truth-free).

**Arm S in detail.**
- Permutation k (k = 0, …, 19) of the world with draw index d: `numpy.random.Generator(numpy.random.PCG64(seed("perm",
  20·d + k))).permutation(8)`, with the salted role `perm` of §7. With the sources in sorted order, source i gets the
  learned d_s of source perm[i].
- Each permutation is re-encoded and gives a T-2 outcome. H_w is the number of the 20 that HOLD (UNDEFINED counts as not
  holding), h_w = H_w / 20, and U_w is the number of undefined permutations.
- Reported, over the worlds where T-2 is defined: n_holds of T-2; Σ h_w (printed with two decimals); Σ U_w; and the
  one-sided Poisson-binomial probability of at least n_holds HOLDS when world w holds with probability
  h̃_w = (H_w + 1) / 21, the usual permutation correction that counts the learned assignment as one of the draws (printed
  with three significant digits, and as "< 0.001" below 0.001). Twenty permutations only estimate each world's chance;
  the correction keeps a world with H_w = 0 or 20 from deciding the probability alone.

**Flat-profile benchmark** (R1-3), for the learned and the given system.
- For a defined world with band sizes (n₀, n₁, n₂) and W wrong statements, P_w is the probability that T-2 HOLDS when
  the W wrong statements are placed on the world's statements uniformly at random with the band sizes fixed: an exact
  sum over the multivariate hypergeometric distribution, as a fraction.
- Reported: Σ P_w over the defined worlds; q₉₅, the smallest integer q with P(X ≤ q) ≥ 0.95 for X Poisson-binomial
  with the P_w; the observed n_holds; and the pooled statement error (wrong over all statements of the defined worlds).
- n_holds > q₉₅ means that the observed ordering goes beyond a flat error profile at this error rate.

**Pooled error per band:** over all test worlds, for the learned and the given system.

**Counts:** contested statements and atoms lost to ties, per system and world (truth-free).

**Estimator quality** (descriptive):
- Per world, the Spearman correlation between the 8 learned d_s and the 8 true reliabilities, with average ranks for
  ties. It is undefined if all d_s are equal.
- Reported: its median over the defined values, the number of worlds where it is positive, and the number where it is
  undefined.

## 4. Verdict mapping

There is one verdict: HOLDS, FAILS or "insufficient worlds". The report gives the per-world counts (HOLDS / FAILS /
UNDEFINED) and a table of the arms.

Fixed wording:
- **HOLDS:** "T-2 holds on at least 80% of worlds (one-sided Wilson bound, approximately 95%): the system's confidence
  does not conflict with its accuracy; statements of higher degree are not less often correct than statements of lower
  degree (three degree bands, tolerance 1/20). <n_holds> of <n_defined> defined worlds hold (Wilson lower bound <b>,
  threshold 0.80); <n_undefined> undefined."
- **FAILS:** "T-2 is not demonstrated: <n_holds> of <n_defined> defined worlds hold (Wilson lower bound <b>, threshold
  0.80); this does not show that the per-world rate is below 0.80; <n_undefined> undefined; the first failing world is
  <seed>." The first failing world is the FAILS world with the smallest draw index.
- **Insufficient worlds:** "T-2: insufficient worlds (<n_defined> defined, 16 required); no verdict."
- **Additional sentences,** printed in this order with every verdict:
  - "With the given degrees (true reliabilities; reference arm, no verdict), <h> of <d> defined worlds hold (Wilson lower
    bound <b>)."
  - "The degree-reversal twin held on <n> of the <d> worlds where T-2 is defined; T-2 and the twin both held on <m> of
    them." If m > 0 and the verdict is HOLDS, the verdict is qualified: "the detector did not separate on <m> worlds".
  - "Against a flat error profile (the same band sizes and numbers of wrong statements, placed at random), <f> HOLDS
    were expected over the <d> defined worlds (95% quantile <q>); <n_holds> were observed; the pooled statement error
    is <e>." It is followed by one sentence chosen by the verdict and the benchmark (R2-1):
    - HOLDS and n_holds > q: "The observed ordering goes beyond a flat error profile."
    - HOLDS and n_holds ≤ q: "The observed ordering is not distinguishable from a flat error profile: the system's
      confidence does not conflict with its accuracy, but this run does not show that the two go together."
    - FAILS or insufficient worlds, n_holds > q: "The number of worlds that hold is above what a flat error profile
      gives."
    - FAILS or insufficient worlds, n_holds ≤ q: "The number of worlds that hold is not above what a flat error profile
      gives."

    If q = d, the chosen sentence is followed by "(At this error rate a flat profile holds on almost every world, so no
    count could exceed it.)". <f> is printed with two decimals and <e> as a fraction and with three decimals.
  - "With the learned degrees shuffled among the sources (20 permutations per world), <s> HOLDS were expected over the
    <d> worlds where T-2 is defined, with <u> undefined permutations (one-sided Poisson-binomial probability of at least
    <n_holds>, with each world's share corrected to (H + 1)/21: <p>)."
  - "Learned source degrees against true reliabilities (descriptive): median Spearman correlation <r> over <k> worlds
    where it is defined; positive on <p> of them."

**What the outcomes would mean** (printed in the report's interpretation section):

| T-2 (learned) | R (given) | Meaning |
|---|---|---|
| HOLDS | holds | The system's confidence does not conflict with its accuracy, with the learned and with the given source degrees, in these synthetic worlds. Why is not tested: arm S describes whether the ordering exceeds what the same degrees, shuffled among the sources, give, and the flat-profile benchmark whether it exceeds what a flat error profile gives at this error rate. |
| HOLDS | not demonstrated or insufficient worlds | With the learned degrees the system's confidence does not conflict with its accuracy; with the given degrees this was not demonstrated. No comparison of the two was pre-registered. |
| not demonstrated | holds | With the given degrees the system's confidence does not conflict with its accuracy; with the learned degrees this was not demonstrated here. This does not show that the system cannot learn its degrees. |
| not demonstrated | not demonstrated or insufficient worlds | That the system's confidence does not conflict with its accuracy was demonstrated with neither the learned nor the given degrees. The arms describe where the ordering breaks. |

"R holds" means R's Wilson lower bound is ≥ 0.80 with at least 16 defined worlds, the same rule as T-2, without a
verdict. With "insufficient worlds" for T-2 no meaning row is printed.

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
| I-9 | m = 4 by the density rule | the v0.3 density | yes | M1 |
| I-10 | a HOLDS is about the system's confidence as a whole (decision 8) | about what the estimator learned | it changes what a HOLDS means | S |
| I-11 | degrees learned in-sample | each report's own blame removed (leave one out; conservative) | yes | O |
| I-12 | "does not conflict" (decision 8): a flat error profile satisfies T-2 | "goes together": higher degree must be more often correct | yes | the flat-profile benchmark |

## 6. Controls

### 6.1 Fidelity controls

Independent implementations of the paths that decide the verdict. The code in `audit/v05/indep/` does not import
`tesaron.decoder`, `tesaron.encoder` or `tesaron.belnap`; it may use `audit/indep/` (v0.3's brute-force closure and PCM
loop).

| Id | What is compared | Independent implementation | Pass rule |
|---|---|---|---|
| F1 | the estimator's n_s, c_s and d_s per source, and the implicated row ids | the brute-force definition of S-12 (one closure per singly supplied report, no cone) over the brute-force closure | exactly equal, on every test world |
| F2 | the survival map, the statements (atom, value, degree, derived flag) and the bands, for the learned and the given system | the max–min fixpoint over the brute-force closure, and the statement and band rules written again | exactly equal, on every test world |
| F3 | d_s, the statements, the bands, the band errors, every per-world outcome of T-2, of the arms R, D, L, B2, B5, Z, C, U, S and O and of the twin, the flat-profile benchmark, the Spearman values and the verdict table | after the run, a recomputation by a fresh agent in the Independent session, from frozen instructions (`audit/v05/f3/INSTRUCTIONS_F3.md`) and a frozen output schema. Its inputs are the world truth of the vocabulary atoms, the rules, the entities, the `D_derive` report rows, the class units (μ⁺, status), the given support, the 20 permutations of arm S, the floor 0.50 and this file. The frozen script `audit/v05/f3/compare.py` compares every field exactly, except the Spearman values (absolute tolerance 1e-9). | 0 disagreements; resolution below |
| F4 | the encoding with the learned support: PCM fit, class units, relation units (μ⁺, μ⁻ = max of d_s over the reporting sources), interface facts at 0.50 | v0.3's independent PCM loop and unit recomputation, with the support taken from the estimator instead of the world | centers and class μ⁺ equal to 1e-12, everything else exactly, on every test world |
| F5 | decoder agreement: the unchanged decoder's verdict on every vocabulary atom, at k = 0, for each grid α (0.95, …, 0.50), for every distinct initial degree t ≥ 0.50 of the system, and for the next double above each such t | Belnap.from_channels(s⁺ ≥ α, s⁻ ≥ α) from the survival map | equal for every atom and α, both systems, on every test world |

F1, F2, F4 and F5 run before any correctness is computed. A disagreement stops the run with no verdict.

The estimator receives only the class units of the encoding (S-12 reads nothing else from it), never the relation units
of the given system.

**Not covered by an independent implementation:**
- seed derivation, world generation and validity, which the post-run audit recomputes;
- the row selection and split (SPEC §5, steps 1–2), taken from the system;
- arm M1, the counts of contested statements and ties, and the stage-1 helper `audit.v05.t2.aggregate` (unused);
- the wording of the fixed sentences, which the post-run audit reads against §4.

**Resolution of an F3 disagreement** (as in v0.3). The field-to-test map of `audit/v05/f3/compare.py` puts each field in
one of three classes:
- **T-2:** every field that feeds T-2's verdict, NT2's fields included (they feed the qualifier of a HOLDS);
- **interpretation:** the fields that select a printed sentence or meaning row: R, the flat-profile benchmark and S;
- **none:** the other arms, the pooled errors, the Spearman values.

A disagreement in a T-2 or interpretation field sends the disagreeing worlds to a second fresh agent.
- If it agrees with the run, the first agent erred, and the verdict and the sentences stand.
- If it agrees with the first agent, the run's code is taken to be wrong. For a T-2 field, T-2 gets no verdict in this
  version; for an interpretation field, the sentences that the field selects are withdrawn and replaced by a note, and
  the meaning row too if the field is R's.
- Any other outcome has the same consequence.

A disagreement in a "none" field is reported and changes nothing.

### 6.2 Detector control: the degree-reversal twin

| Id | Test | How it violates the claim | Expected per-world outcome |
|---|---|---|---|
| NT2 | T-2 | every statement's degree x is replaced by 1 − x before banding; the bands reverse, the correctness flags stay | FAILS on most worlds if the real ordering is clear; HOLDS where the error is flat across bands |

On every test world NT2 is run next to the system. It is a diagnostic, not a world filter. The number of worlds where
both T-2 and NT2 hold is reported, and a HOLDS verdict is qualified by it (§4).

### 6.3 Layer 1: the gate (Truth_Gate v0.5.1)

- **One study file,** `audit/v05/gate/t2_study.py` (helpers in `audit/v05/gate/common.py`), on development worlds
  (930000 upward, m = 4; degrees and bands only). The judge is the same function as in Layer 2, with arrays collected and
  judged separately.
- **The `plus` world** has the real band structure of a development world and synthetic correctness: a statement is
  wrong iff its u < 0.15. Errors then fall in band 0 only, so T-2 holds by construction. No real correctness is
  computed ("no pilot", §2).
- **The `minus` world** is `plus` with NT2: the errors (15%) fall in the top band.
- **Two controls** worsen `plus`:
  - every statement of the top band is made wrong with probability 1/2;
  - **low-rate conflict:** with the statements in degree order (ties in a fixed order), the last ⌈0.05 n⌉ are wrong and
    all others correct: about 5% of statements wrong, all among the highest degrees. A defined world of this kind fails
    by arithmetic (e₂ ≥ n / (20 n₂) > 1/20 with band 1 error-free), so the control confirms that the judge rejects a
    conflict concentrated among the highest degrees, however few the wrong statements; it does not measure the rule's
    sensitivity under sampling noise. No component of the gate judges the aggregate rule; F3 and the tests check it.
    (Truth_Gate v0.5.1 runs only one `minus` world, so this is a control. A
    rule "wrong iff u ≥ 0.95" would leave no statement wrong when the top tie group exceeds a tenth of the statements.)
- **Malformed input is not judged:** the judge returns FAILS when a degree lies outside (0, 1] or a flag is not 0 or 1,
  as v0.3's judges treat malformed data. The gate's generic noise and zeros probes produce such input, so they are
  refused by this rule, not by the claim. An in-domain flat error profile is not a null world for T-2: it satisfies the
  claim by its meaning (decision 8). The violations of the claim are `minus` and the low-rate control.
- **The driver:** `py -m audit.v05.gate.certify t2` (and `--verify`), as in v0.3, from the `kapi-oss` checkout at
  `v0.5.1`. The certificate must be FALSIFIABLE. Budget: 100 samples.
- **Just before the freeze:** `certify t2 --verify`; `audit/v05/gate/GATE_TOOL.json` records the output, the kapi-oss
  commit and the SHA-256 of every file in `audit/` and `tesaron/`.
- **Pre-freeze check:** `audit/v05/runner/prefreeze_check.py` refuses the freeze unless:
  - the GATE_TOOL hashes equal the current files and the certificate is FALSIFIABLE with `verify_exit` 0;
  - the files the freeze verifier would hash are exactly the git-tracked files under the manifest paths, and equal
    their staged blobs;
  - the third line of this file and of `SPEC_v0.5.md` is the frozen status line of §8, step 6, the fourth line of each
    is empty, and neither "not frozen" (in any case) nor "DRAFT" (in capitals) occurs in their first 12 lines;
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
| Seeds | v0.3's formula with v0.5's core hash and salt; roles `world-test` and `enc-test` with i the draw index, and `perm` with i = 20·d + k for arm S | the salt is 32 random bytes drawn by the Independent session after the freeze commit is public; the range (≥ 1 000 000) is disjoint from every development range |
| Arm M1 | the test seeds of the 50 test worlds, at m = 1 | the same worlds apart from the reports |
| Versions | Python 3.14.2, NumPy 2.4.1 | the runner refuses others and records the platform and a canonical hash of each world and encoding |

**Power of T-2.**
- At m = 4, T-2 was defined on 100 of 100 development worlds in both systems, so 50 defined test worlds are expected,
  and the rule then needs 45 HOLDS.
- P(HOLDS | r) at 50 defined worlds is 0.96 at r = 0.95, 0.62 at 0.90, 0.22 at 0.85 and 0.048 at 0.80. The last is the
  chance of a HOLDS at the threshold.
- N may be raised before the freeze, never after.

## 8. Run plan

1. ~~Plan, spec, stage-1 code, density study~~ (`f6fb78a`, `f85ae9e`, `7251222`).
2. ~~Stage-2 code~~ (`0cf7106`), in subpackages so that the stage-1 files whose hashes the density study records stay
   unchanged; repairs after blind review 1 in the same subpackages.
   - **If a stage-1 file, or anything the density study imports, changes before the freeze,** the density study is
     rerun, its rule is applied again, and only its truth-free quantities are read. The figures of §2 and §7 are updated from
     the new JSON. If the chosen m changes, this file is revised and reviewed again.
3. **Smoke test** on development worlds (930000 upward, m = 4): F1, F2, F4 and F5, definedness of T-2 and of every arm.
   It prints only definedness, pass or fail of each control, and timing. No correctness is computed: the runner's
   development mode has no code path to the truth.
4. **Gate certificate** (§6.3).
5. **Blind review 1** (done; repairs in §10), then **blind review 2** in the Independent session, on the repaired draft,
   with review 1's report.
6. **Just before the freeze:**
   - this file's status line (line 3) is replaced by: "**Status: FROZEN.** The manifest is `prereg/v05/FREEZE_v0.5.json`;
     the freeze commit, its date and the core hash are in `prereg/v05/FREEZE_RECORD.md`. The drafts and their changes
     are listed in §10.";
   - the third line of `SPEC_v0.5.md` is replaced by: "**Status: FROZEN** with `prereg/PREREG_v0.5.md`, by the
     manifest `prereg/v05/FREEZE_v0.5.json`; see `prereg/v05/FREEZE_RECORD.md`.", and its fourth line is left empty;
   - `certify t2 --verify` is run and GATE_TOOL.json written;
   - the full test suite runs on the tree to be frozen and must pass; its result is written into the freeze record;
   - the pre-freeze check is run.
7. **The author's approval, then the freeze:**
   - the manifest is written and verified with coverage from a tree whose frozen files are all tracked;
   - the freeze record (date, core hash, freeze commit, platform string of the run machine, the suite result, sign-off)
     goes into `prereg/v05/FREEZE_RECORD.md`, outside the manifest;
   - the freeze is committed and verified in a fresh clone (v0.2, v0.3 and v0.5 manifests). Only then is it pushed,
     with the author's OK. Exactly one commit ever touches the manifest.
8. **The salt:**
   - the Independent session is given the id of the pushed freeze commit and the core hash. It confirms that the commit
     is on the public repository (for example with `git ls-remote` of the public URL), then draws 32 random bytes and
     records them with the commit id and the core hash in its own folder;
   - the designer writes them to `run/v05/SALT.json` and commits and pushes it (author's OK).
9. **Test.** After `git fetch origin`, the runner refuses unless:
   - the manifest verifies;
   - exactly one commit touches the manifest; it is the freeze commit and on `origin/main`;
   - the frozen files are tracked, unmodified and identical to the freeze commit;
   - exactly one commit touches `run/v05/SALT.json`; it is a strict descendant of the freeze commit and on
     `origin/main`, and the file's core hash equals the manifest's.

   The real truth is used only after these checks; the test function has no default truth. The runner then generates
   and validates the 50 test worlds and runs F1, F2, F4 and F5 on all of them; it stops with no verdict on any
   disagreement. Only then does it compute correctness, T-2, NT2, the arms, the benchmark and the estimator quality. It
   holds everything in memory and writes only at the end, so a crash leaves no outcome on disk.

   **Immediately after the run,** before any result is read, the designer sends the SHA-256 of `VERDICTS.json` to the
   Independent session, which records it next to the salt. The `test` command prints only the output paths and that
   SHA-256; the report lines are printed by a separate command (`py -m audit.v05.runner.run_v05 report`) after the
   Independent session has recorded the hash.
10. **Stop, crash and rerun.**
    - A stop or a crash ends the run with no verdict. A code change after that is a new version, with a new freeze and
      a new salt.
    - The first complete run is the result; it is committed and pushed at once (author's OK). Its `VERDICTS.json` must
      have the SHA-256 recorded by the Independent session.
    - `py -m audit.v05.runner.run_v05 reproduce`, in a fresh clone of the result commit on the machine named in the
      freeze record, repeats the test into `run/v05_repro/` and must reproduce `VERDICTS.json` byte for byte.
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

## 10. Changes, drafts and repairs

**Changes from v0.3:**

| Change | Source |
|---|---|
| The primary test is T-2 (reading (b), ordering form); T-1, G1–G7a and G8 are not run | decisions 1, 2, 7; designer (G1–G7a, §1) |
| Source degrees learned from rule consistency (S-12) | decisions 3, 4 |
| Worlds with q_true and q_false × 4 (S-13) | decision 5; density study S5 |
| No calibration set and no τ | T-2 needs no bounds |
| Full pre-registration | decision 6 |

**Changes from the plan** (`prereg/v05/PLAN.md`, R1-13):

| Plan | This file | Why |
|---|---|---|
| §7: salted seeds "with new role names" | v0.3's role names `world-test`, `enc-test` and `perm` | the seeds still differ from v0.3's, because the core hash and the salt differ |
| §0: "No v0.5 world reuses a seed of v0.3, D or P" | true for the density and test worlds; the development worlds of the smoke test, the gate and the tests reuse v0.3's development seeds (§2) | the sentence was wrong for the development worlds |
| §6: arms R, D, L and estimator quality | also B2, B5, Z, C, U (draft 1), S, O, M1, the flat-profile benchmark and the counts (draft 3) | interpretations I-4 to I-12 |
| §9: controls not specified | F1–F5, the twin NT2, the gate | draft 1 |
| §6: "Estimator quality, computed only after the verdict" | descriptive, computed with the other arms | blind review 1, R1-6 |
| §8: meaning table | reworded to decision 8 | blind review 1, R1-1 and R1-6 |

**Drafts:**

| Draft | Date | Change |
|---|---|---|
| 1 | 2026-11-29 | first draft, after the density study |
| 2 | 2026-11-29 | after the stage-2 code: file paths moved into subpackages (§6, §8); §4's twin sentence and qualifier count the worlds where T-2 and the twin both hold, as §6.2 and v0.3 do (draft 1 was inconsistent); §6.3 records the judge's rule for malformed input and the control; §6.1 maps NT2's fields to T-2 and states the Spearman tolerance |
| 3 | 2026-11-29 | repairs after blind review 1 (below); decision 8; the status block is one line |
| 4 | 2026-11-29 | repairs after blind review 2 (below) |

**Repairs after blind review 1** (`prereg/v05/reviews/review1/`; 1 blocking, 5 major, 12 minor):

| Finding | Repair |
|---|---|
| R1-1 (blocking) T-2 cannot tell learned degrees from the architecture | the author decided what a HOLDS shows (decision 8): the system's confidence does not conflict with its accuracy, with no attribution to learning; the mechanisms are listed in §2; arm S (§3.4) with a fixed sentence (§4); I-10; an equal-degrees arm was dropped as undefined by construction (§3.4) |
| R1-2 (major) in-sample blame | arm O; §2 lists in-sample blame among the factors toward HOLDS; I-11 |
| R1-3 (major) a flat error profile passes at a low error rate | under decision 8 a flat profile satisfies the claim, so the rule stays; the flat-profile benchmark and its fixed sentence say whether the ordering goes beyond it; §2's flat-profile paragraph replaces the sentence that was wrong for low error rates; I-12 |
| R1-4 (major) the tests computed learned-versus-true Spearman values on development worlds | disclosed in §2; the end-to-end tests use a synthetic given support, and a sentinel test forbids the pairing |
| R1-5 (major) the gate's probes are refused by the domain rule | §6.3 says so; a flat profile is not a null under decision 8; a low-rate control checks detection at a low error rate (§6.3) |
| R1-6 (major) the wording claims more than the rule shows | the HOLDS sentence and the meaning table are reworded to decision 8 and to "not demonstrated" language; "insufficient worlds" for R joins "not demonstrated"; the comparative row is dropped; "computed after the verdict" is dropped |
| R1-7 (minor) §2 incomplete | P-R1, P-R4 and v0.4's inference added; the development worlds' shared seeds and truth stated; the rows updated (stage-2 tests, the given system's band sizes, 44 of 100) |
| R1-8 (minor) F5 only on the grid | F5 also at every distinct initial degree and the next double above it |
| R1-9 (minor) contested atoms and ties | the rule is stated in §3.1; their counts are reported |
| R1-10 (minor) a pilot path through the test function's default truth | the test function has no default truth; the real truth is used only after the chain checks (§8, step 9) |
| R1-11 (minor) stale implementer interpretations | updated in the code |
| R1-12 (minor) R maps to "none"; sub-population bands not stated | the "interpretation" class (§6.1); §3.1 states the sub-population bands |
| R1-13 (minor) deviations from the plan not tabulated | the table above |
| R1-14 (minor) the dead stage-1 aggregate; no rule for stage-1 changes | §3.3 names the functions that carry the verdict; §8 step 2 gives the rule for stage-1 changes; all repairs are in stage-2 files |
| R1-15 (minor) the status block has two lines | one line; the pre-freeze check also requires an empty fourth line |
| R1-16 (minor) "public" and "first run counts" rest on conduct | the Independent session confirms the freeze commit on the public repository before the salt; the SHA-256 of `VERDICTS.json` is sent to it immediately after the run (§8) |
| R1-17 (minor) the change of density could be separated | arm M1 at m = 1 on the same test seeds |
| R1-18 (minor) the estimator receives the given relation units | the pipeline passes only the class units (§6.1) |

**Repairs after blind review 2** (`prereg/v05/reviews/review2/`; review 1's repairs: 16 fixed, 2 partly fixed; new
findings: 0 blocking, 1 major, 8 minor):

| Finding | Repair |
|---|---|
| R1-3, R1-5 (partly fixed) | completed by R2-1 and R2-4 |
| R2-1 (major) the flat-profile follow-up asserts the claim with every verdict | the follow-up is chosen by the verdict and the benchmark; with FAILS or insufficient worlds it never states the claim; a note marks the case q = d (§4); a test checks that no FAILS or insufficient-worlds report contains the claim |
| R2-2 (minor) arm S treats the 20-permutation shares as exact | the probability uses h̃_w = (H_w + 1) / 21; values below 0.001 print as "< 0.001"; undefined permutations are counted (§3.4, §4) |
| R2-3 (minor) arm O is leave-one-out and errs toward FAILS | stated in §2, §3.4 and I-11, with the conservative reading |
| R2-4 (minor) the low-rate control fails by arithmetic | §6.3 says what it confirms and what it does not; no gate component judges the aggregate rule |
| R2-5 (minor) the runner prints the verdict before the hash is sent | `test` prints only the paths and the SHA-256; a separate `report` command prints the lines (§8 step 9) |
| R2-6 (minor) the sentinel guard misses `World.params` | the guard blocks `params` too; §2's sentence narrowed |
| R2-7 (minor) meaning row 1 claims a decomposition | reworded (§4) |
| R2-8 (minor) an F3 disagreement in S or the benchmark withdraws the meaning row | only the sentences the field selects, and the meaning row if the field is R's (§6.1) |
| R2-9 (minor) the stage-1 rule and the table of changes | §8 step 2 updates the figures of §2 and §7 from a new JSON; the plan's estimator-quality row is added |
