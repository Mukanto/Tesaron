# Tesaron v0.5: plan for testing reading (b) of the thesis (written before any code or run)

**Status: plan.** Written on 2026-11-29, before any code of v0.5 exists and before any of its numbers are seen. It is
committed before the code. The spec amendments (`SPEC_v0.5.md`), the code, the density study and the pre-registration
(`prereg/PREREG_v0.5.md`) follow it. A change after a number has been seen is a deviation and is reported as one.

## 0. Decisions and what is known in advance

The author's decisions, 2026-11-29 (wiki `kararlar.md`, callouts "Tesaron v0.5: …"):

| # | Question | Decision |
|---|---|---|
| 1 | Reopen the closed line? | Test reading (b) of thesis A-7, "confidence and accuracy go together". The v0.2–v0.4 verdicts stand; (b) is declared as a new hypothesis. |
| 2 | Form of (b) | **Ordering**: statements of higher degree are, within a tolerance, not less accurate than statements of lower degree. Only the order of degrees is meaningful (SPEC §2: a membership degree is not a probability; A-2: max). Degrees are carried with min. No calibration arm. |
| 3 | Scope | **A system that learns the source degrees from the data** instead of being given them. The system and the test change together, knowingly. Claude adds a reference arm with the given degrees (§6) to soften this. |
| 4 | Learning principle | **Consistency with the rules**: a source whose reports lead to a conflict (B) in the decoder gets a lower degree. Claude designs the details here, before code and data. |
| 5 | Worlds | **Report density chosen blind**: the v0.3 generator, with q_true and q_false scaled by one multiplier, chosen by a criterion that uses no truth. |
| 6 | Rigour | **Full pre-registration**, at v0.3's level, with a verdict. |
| 7 | Statements tested | **All statements** (observed and derived). Derived statements alone are reported without a verdict. |

**What was seen before this plan,** and why it matters:
- **Study D** (v0.4) read the crisp decoder's outcomes on v0.3's development worlds (930000 upward) and, post hoc, on
  v0.3's test worlds. About nine in ten new false conclusions on T-1-failing steps rest on wrong relation reports that
  a lower α admits. With the given degrees, lower-degree evidence is more often wrong. This favours (b) with given
  degrees, and (b) was formulated after seeing it.
- **Pre-study P** (v0.4) read the correctness of facts on its worlds (980000 and 980500 upward).
- **A design fact, derived from the generator's parameters, not measured:**
  - In v0.3 worlds a relation report's degree is its source's true reliability ρ.
  - q_true and q_false make a source consider about as many true atoms as false ones (expected about 8.6 and 8.2).
  - So a single report of degree ρ is correct with probability ≈ ρ, and with the given degrees ordering holds for
    observed relation statements by construction.
  - This is why the reference arm (§6) has no verdict.
- **Not seen:** any output of the estimator below, any world at a multiplier above 1, any value of T-2. No v0.5 world
  reuses a seed of v0.3, D or P.

## 1. Hypothesis and test

- **H-b (reading (b) of A-7, ordering form):** in the system's output, a statement made with a higher degree is not
  less often correct than a statement made with a lower degree.
- **T-2:** H-b judged per world over three degree bands (§5), aggregated over the test worlds by T-1's Wilson rule. The
  system is the v0.3 system with one change (§2), on v0.3 worlds with one change (§3).

## 2. System change S-12: source degrees learned from rule consistency

In v0.1–v0.3 the context's support degree of a source is its true reliability (`support_degrees_from_world`, SPEC §4).
In v0.5 it is computed from the encoding by the estimator below. The encoder, the interface, the rules, pass 1 and
the metrics are unchanged; k = 0 throughout (no abduction).

**Inputs** (and nothing else):
- the report rows in `D_derive` (row id, source, atom, polarity);
- the class units from `D_derive` (their μ⁺, the PCM typicality);
- the context's rules and vocabulary.

**Not used:**
- the world's truth, its base facts and its true reliabilities;
- the given support degrees;
- `D_validate`, which stays reserved for `validation_agreement` (SPEC §5.6).

**Definition:**
1. **Evidence.** F contains one fact (POS, a) or (NEG, a) per `D_derive` report, by its polarity. It also contains
   (POS, c) for every class unit c with status `OBSERVED` and μ⁺ ≥ α_e, where α_e = 0.7.
2. **Conflicts.** C(F) is the set of vocabulary atoms that have both channels in the pass-1 closure of F (the
   decoder's own `seminaive_eval`, with the context's rules).
3. **Implicated report.** Let F₋ᵣ be F without report r. The fact r supplies stays in F₋ᵣ when another `D_derive`
   report or a class fact also supplies it. Report r is implicated iff C(F₋ᵣ) ≠ C(F). The closure is monotone, so
   C(F₋ᵣ) ⊆ C(F) always.
4. **Degree.** With n_s the number of `D_derive` reports of source s and c_s the number of them that are implicated,
   d_s = (n_s − c_s + 1) / (n_s + 2), as a `Membership`. A source with no report gets 1/2.
5. **Re-encoding.** The encoding is recomputed with support d. It is asserted that the selected, derive and
   validate rows and the PCM fit are identical to the first encoding: selection and PCM do not depend on support.
   Only the relation units' degrees change: μ = max over the reporting sources' d_s, as in A-2.

**Why each choice** (from principle, not from data):
- **Counterfactual per report.** The decision says a source is lowered when its reports lead to a conflict. A report
  is blamed only if a conflict depends on it, the counterfactual closure of study D.
  - A report backed by another report or by a class fact is not blamed, so agreement protects.
  - When two reports conflict directly, both are blamed: the estimator cannot tell which one is wrong.
- **Class facts at α_e = 0.7.**
  - They are the only evidence that does not come from the sources, so they anchor single-source reports. For
    example, a wrong relation report that derives a class atom contradicted through R6.
  - 0.7 is the author's single threshold (A-3).
- **Laplace's rule of succession** (n − c + 1)/(n + 2).
  - It is the standard estimate of a rate from n trials with c failures under a uniform prior, and it lies in (0, 1).
  - It needs no tuning parameter.
  - At equal c/n it ranks the source with more evidence higher.
- **What d_s is not:**
  - d_s is not an estimate of reliability. It is the estimated share of a source's reports that are not individually
    responsible for a conflict.
  - T-2 depends only on the order of degrees, but the scale of d_s is not irrelevant. Derived statements take the
    minimum over source degrees and class typicalities, and the bands pool both. The plan fixes the scale by the
    Laplace rate and allows no rescaling.

## 3. World change S-13 and the density study S5 (no truth used)

**Worlds:**
- v0.3 worlds (SPEC_v0.3 S-10) with q_true = 0.1875·m and q_false = 0.0075·m for one multiplier m.
- Everything else is as in v0.3: 8 sources, reliabilities drawn per world from U(0.55, 0.97) by the same stream,
  overlap fraction 0.8, prototype radius 3.0.
- Scaling both q values by the same m keeps the ratio of true to false atoms a source considers, so a single report
  stays correct with probability ≈ its source's reliability.

**Why:** the expected values in v0.3 worlds are about 9 `D_derive` reports per source and, by a rough estimate,
fewer than one implicated report per source. The estimator would be mostly noise, and the test would measure scarcity.

**Density study S5:**
- **Grid:** m ∈ {1, 1.5, 2, 3, 4, 5}.
- **Worlds:**
  - for each m, the first 100 valid worlds from world seeds 850000 + i and encoder seeds 860000 + i;
  - the same seed sequence for every m;
  - validity is v0.3's rule (D5, unchanged);
  - these ranges are disjoint from every earlier development range (900001, 930000–999999) and from salted seeds
    (≥ 1 000 000).
- **Quantity:** per world, the median over the 8 sources of c_s (the mean of the two middle values).
- **Criterion:** the median of that quantity over the 100 worlds is at least 5. Five is the conventional minimum
  count for treating a rate as estimated (the rule of five for expected counts); it was the example in the author's
  decision.
- **Choice:** the smallest m in the grid that meets the criterion. If none does, the study stops and the author
  decides.
- **Also reported, all truth-free:**
  - the median n_s;
  - |C(F)|;
  - the number of distinct d_s per world and the share of worlds with 8 distinct values;
  - T-2's definedness share (band sizes need degrees and statements, not truth, §5);
  - the time per world.
- **Truth is never used:**
  - The estimator, the statements and the band sizes take no world object.
  - World validity uses the world's truth for |H| (D5) but returns only valid or invalid and a reason.
  - A test runs the study path with the given support replaced and asserts identical estimator output.
  - A forbidden-key scan rejects any correctness, truth or reliability field in the study's output.

## 4. The degree of a statement

- **Initial facts:**
  - the interface facts of the encoding with support d, each with its unit's degree on its channel: μ⁺ for (POS, a)
    and μ⁻ for (NEG, a);
  - a relation unit's degree is the max of its reporting sources' d_s, a class unit's degree is its typicality;
  - only facts with degree ≥ 0.50, the lowest α of the grid (D3), take part.
- **Survival degree of a closure fact f:**
  - s(f) is the largest t, over the distinct initial degrees ≥ 0.50, such that f is in the pass-1 closure of the
    facts with degree ≥ t;
  - s(f) = 0 if f is not in the closure at 0.50;
  - s(f) equals the largest, over the derivations of f, of the smallest premise degree (the possibilistic closure
    with min);
  - tests assert the equality with a direct max–min fixpoint.
- **Statement of atom a:**
  - with s⁺ = s(POS, a) and s⁻ = s(NEG, a): (T, s⁺) if s⁺ > s⁻; (F, s⁻) if s⁻ > s⁺; no statement if they are equal;
  - for every α in (s⁻, s⁺], the unchanged decoder's verdict on a is T, and symmetrically for F;
  - the statement is correct iff its value equals W(a).
- **Derived statement** (descriptive arm only): the statement whose degree is s, when a ∉ I at α = s, i.e. the atom's
  own unit degrees on both channels are < s. This is new_false's scope at that α.

## 5. T-2 in a world

- **Population:** all statements of the world (decision 7); n_w of them.
- **Bands:**
  - for a statement of degree x, u = (L + E/2) / n_w, where L counts the statements of degree < x and E those of
    degree = x;
  - the band is 0 if u < 1/3, 1 if 1/3 ≤ u < 2/3, and 2 otherwise;
  - ties stay in one band, and the rule is invariant under any strictly increasing transformation of all degrees.
- **Defined:** each band holds at least 20 statements.
- **Error of a band:** the share of its statements that are wrong, as an exact fraction.
- **HOLDS:** e₁ ≤ e₀ + 1/20 and e₂ ≤ e₁ + 1/20, where band 2 is the highest degree.
- **Why these numbers:**
  - The tolerance 1/20 is T-1's δ, one wrong statement in twenty.
  - With at least 20 statements per band, one statement moves a band's error by at most 1/20, so the tolerance is not
    below the numerical resolution.
  - Three bands is the smallest number for which ordering is more than one comparison.
- **Aggregate:**
  - T-2 HOLDS if the one-sided 95% Wilson lower bound of the HOLDS share among defined test worlds is at least 0.80
    (T-1's rule).
  - Reported: the counts, the bound, the number of undefined worlds, and the variant that counts undefined worlds as
    FAILS.

## 6. Arms without a verdict

- **Reference arm R:**
  - T-2, computed identically, on the same worlds and encoder seeds with the given support (true reliabilities, the
    v0.3 system), with its Wilson bound;
  - it is expected to hold for relation statements by construction (§0);
  - it says whether the test can pass when the degrees are right.
- **Derived statements only:** T-2's rule on derived statements (§4), learned and given.
- **Relation atoms only:** T-2's rule on statements about relation atoms, learned and given. Class statements carry
  typicalities that the estimator does not touch; this arm isolates what the estimator changes.
- **Pooled error per band:** for both arms.
- **Estimator quality,** computed only after the verdict: per world, the Spearman correlation between d_s and the true
  reliabilities; its median, and the share of worlds where it is positive.

## 7. Test worlds and power

- **Test worlds:**
  - 50 valid worlds at the chosen m;
  - seeds from v0.3's salted formula with new role names, the salt drawn by the Independent session after the freeze
    is public;
  - no calibration set: T-2 needs no τ.
- **Power** (analytic):
  - With 50 defined worlds, the Wilson rule needs 45 HOLDS.
  - If the per-world HOLDS rate r is 0.95, T-2 HOLDS with probability 0.96; at r = 0.90 with 0.62, at r = 0.85 with
    0.22.
  - With 40 defined worlds (37 needed) the probabilities are 0.86, 0.42 and 0.13.
  - The density study's definedness share enters the pre-registration's power table; N may be raised before the
    freeze, never after.

## 8. What the outcomes would mean (written before any number)

| T-2 (learned) | R (given) | Meaning |
|---|---|---|
| HOLDS | holds | With source degrees learned from rule consistency, the system's more confident statements are not less accurate than its less confident ones, in these denser synthetic worlds. Supports (b) in the ordering form. |
| not demonstrated | holds | Ordering holds when the degrees are given, as constructed, but the system cannot learn them from rule conflicts here. (b) is not demonstrated for a system that must find its own confidence. |
| not demonstrated | fails | Ordering fails even with the given degrees. Propagation by min, or pooling typicalities with source degrees, breaks it, or the test is too strict. The arms of §6 say which. |
| HOLDS | fails | Learned degrees order better than true reliabilities: unexpected; reported and examined, not explained away. |

None of these says anything about natural-language input or about calibration (decision 2).

## 9. Conduct

1. **This plan,** committed with the author's OK.
2. **`SPEC_v0.5.md`:** S-12 and S-13 as above; `SPEC.md` and `SPEC_v0.3.md` are not edited.
3. **Code (`kodlayici`)** in `audit/v05/`, with tests:
   - the estimator;
   - the max–min degrees and their equality with the cut sweep;
   - statements, bands and T-2;
   - the density study;
   - the truth-free checks.

   `kodlayici` runs only unit tests and a value-free `--quick`. `tesaron/` is not modified; the estimator replaces the
   context's support via `dataclasses.replace`.
4. **Density study S5:** the designer runs it and reads only its truth-free quantities.
5. **`prereg/PREREG_v0.5.md`:** T-2, R and the arms in full; claim texts; the deviations table; the power table.
6. **Two blind reviews** in the Independent session (task folder, manifest, transcript checks); fixes before the
   freeze.
7. **Freeze manifest, salt** (Independent), **test run, reproduction** in a fresh clone, **F3** (blind recomputation),
   **blind post-run audit, report.**

Every commit and push needs the author's OK.
