# Tesaron v0.4: pre-study P of a conflict-aware decoder (plan, written before the study is run)

**Status: plan.** Written on 2026-11-29, before any code of the study exists and before any of its numbers are seen. It
is committed before the study runs. The code (`audit/v04/prestudy.py`) and the output (`prereg/v04/PRESTUDY.json`)
follow this plan. A change after the run is a deviation and is reported as one.

- **Decision:** after diagnosis study D, the author read the thesis's "uncertainty" as the undecided share (reading
  (a)) and chose to try a conflict-aware decoder, with this pre-study first (2026-11-29).
- **Kind:** a design study, descriptive, with no verdict. Its readings are fixed below. It informs the author's next
  choice: to pre-register v0.4 with this decoder, to change the decoder, or to close.
- **What it does not compute:** no new_false, new_true or T-1 outcome of either decoder on the pre-study's worlds. The
  metric code may compute new_true and new_false in memory together with the other metrics; the study drops them at
  once and stores, prints and reads none of them. So v0.4's primary test stays prospective for the conflict-aware
  decoder. (Study D did read the crisp decoder's outcomes on other worlds; v0.4 will cite it.)

## 1. The decoder measured, and what follows from its definition

The decoder is the standard inconsistency cut of possibilistic logic, applied to the existing system. Nothing else
changes: the encoder, the interface, the rules and pass 1 stay as they are; abduction is not used (k = 0).

- **Degree of an initial fact:** the unit's degree on that channel. For (POS, a) it is μ⁺(a), for (NEG, a) it is μ⁻(a)
  (SPEC §5: for a relation atom the largest support degree among its reports of that polarity, which equals the
  largest source reliability; for a class atom the typicality, with no NEG fact). The interface admits a fact at α iff
  its degree is ≥ α (SPEC §6).
- **t-cut:** the initial facts with degree ≥ t.
- **Conflict at t:** the pass-1 closure of the t-cut contains (POS, a) and (NEG, a) for some vocabulary atom a.
  Encoded B atoms count as well.
- **Inconsistency level inc:** the largest t at which there is a conflict, taken over the distinct fact degrees.
  "None" if the 0.50-cut has no conflict.
- **Output at α:**
  - if inc is None or α > inc: the closure of the α-cut (the crisp decoder's output);
  - if α ≤ inc: the closure of the facts with degree > inc.

**Consequences that follow from the definition (written before any data):**
- For α > inc the decoder equals the crisp decoder.
- For every α ≤ inc its output is the same, so its uncertainty is the same. T-1 can then compare only the crisp
  decoder's outputs above inc plus one cut point; no pair lies inside α ≤ inc.
- By soundness (study D: no exception), every conflict contains at least one wrong fact. So a conflict always signals
  wrong evidence, but the cut also removes every correct fact with degree ≤ inc (drowning).
- A HOLDS of T-1 under this decoder could come from comparing few steps. The pre-study measures how many remain.

## 2. Worlds

Fresh development worlds, disjoint from every set used so far (v0.3's development ranges and study D's worlds), so that
nothing here can be crossed with study D's outcomes on the same worlds:
- **test worlds:** the first 50 valid v0.3 worlds from world seed 980000 upward, encoder seed = world seed + 10000;
- **calibration worlds:** the first 40 valid ones from world seed 980500 upward, encoder seed = world seed + 10000,
  with v0.3's calibration validity.

The seeds stay below 1 000 000, outside the real seed range. No auxiliary seed is used.

## 3. Quantities

On every test world, at every α of the grid (0.95 … 0.50), k = 0:
- inc, and the grid levels at which the decoder's output differs from the crisp one;
- **exposure** of each newly admitted wrong fact on each adjacent step (as in study D: the wrong facts in
  F0(α_lo) \ F0(α_hi)). A fact f is *exposed* if some conflict atom of the closure of F0(α_lo) disappears from the
  closure of F0(α_lo) \ {f}: f is needed for at least one conflict;
- the four τ metrics (fidelity, deviation, consistency, uncertainty; SPEC §8) of both decoders;
- the facts the cut removes at α = 0.50 (degree in [0.50, inc]): how many are wrong and how many correct, and how many
  of all wrong facts admitted at 0.50 the cut removes.

**τ and definedness:** τ of each decoder by Q-40 at (α₀ = 0.7, k = 0) on its own four metrics over the 40 calibration
worlds (v0.3's rule). Feasibility at each α as in v0.3. A world is *T-1-defined* for a decoder if its feasible k = 0
points have at least two distinct uncertainty values. These are definedness counts, not outcomes.

## 4. Readings, fixed before the run

| Id | Quantity | Reading |
|---|---|---|
| P-R1 | exposure: the share of newly admitted wrong facts (all adjacent steps, pooled) that are exposed | ≥ 0.5: "wrong evidence is mostly exposed after derivation"; < 0.5: "mostly silent even after derivation" |
| P-R2 | inc over the 50 test worlds: median, quartiles, the number of worlds with no conflict, and the share with inc ≥ 0.70 | share ≥ 0.5: "the cut usually falls at or above α₀: the decoder usually stops before the default configuration" |
| P-R3 | T-1-defined worlds under the conflict-aware decoder with its own τ, and the median number of distinct feasible uncertainty values per world | defined ≥ 30: "adequate definedness"; 16–29: "low definedness"; < 16: "T-1 would end in insufficient worlds". Median ≤ 2: "compares a single step" |
| P-R4 | at α = 0.50: precision (the share of removed facts that are wrong) and recall (the share of admitted wrong facts that are removed) | precision ≥ 0.5: "the cut removes mostly wrong evidence"; < 0.5: "the cut removes mostly correct evidence (drowning)"; recall reported |
| P-R5 | the crisp decoder's T-1-defined worlds and median distinct feasible uncertainty values on the same worlds, with its own τ | reported only, as a baseline for P-R3 |

## 5. What the readings would mean (written before the run; options for the author, not decisions)

- **P-R3 "insufficient" or "a single step":** a v0.4 test of this decoder would be nearly vacuous. The pre-study then
  points to closing (3.4) or to another decoder.
- **P-R3 adequate:** a v0.4 can test the decoder. P-R1 and P-R4 then say whether the cut responds to the wrong evidence
  or mainly drowns correct evidence, and P-R2 how early it stops. These would go into v0.4's expected-verdict
  paragraph.
- **P-R1 "mostly silent":** the cut fires on the conflicts that exist, but most of the wrong evidence that study D found
  does not take part in them.

## 6. Conduct

- **Code:** `audit/v04/prestudy.py`, new. It reuses the frozen v0.3 code and study D's helpers and changes no existing
  file. The conflict-aware decoder is a measurement function here, not a change to `tesaron/`. A v0.4 that adopts it
  would add it to the system with a SPEC amendment.
- **Checks in the code:** when inc is None or α > inc, the decoder's closure and four metrics equal the crisp ones; the
  crisp closure equals the system decoder's k = 0 facts (as in D); for α ≤ inc the cut closure has no conflict.
- **Unit tests** (`tests/test_v04_prestudy.py`) on small hand-made inputs: inc (no conflict; an encoded B; a derived
  conflict), the output rule, exposure, precision and recall.
- **Smoke test** (`--quick`): it prints only that every quantity is defined and the checks ran.
- **Full run:** one run by the designer, written to `prereg/v04/PRESTUDY.json` with the code's SHA-256.
