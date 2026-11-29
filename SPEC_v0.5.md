# Tesaron: spec amendments for v0.5

**Status: FROZEN** with `prereg/PREREG_v0.5.md`, by the manifest `prereg/v05/FREEZE_v0.5.json`; see `prereg/v05/FREEZE_RECORD.md`.

- It follows `prereg/v05/PLAN.md` (commit `f6fb78a`).
- `SPEC.md` (v0.2) and `SPEC_v0.3.md` stay authoritative for everything this file does not name; they are not edited.
- The test machinery of v0.5 (T-2, its arms, the test worlds) belongs to the pre-registration, not to this file.

**Rule for the implementer:** as in `SPEC.md`. Do not change a definition. If something is ambiguous, contradictory or
impossible, stop and report it.

## S-12. Source degrees learned from rule consistency

In v0.1–v0.3 the context's support is `support_degrees_from_world(world)`, the true reliabilities (SPEC §4). The v0.5
system replaces it with the output of `estimate_support` below. The encoder, the interface, the rules, the decoder
(pass 1; k = 0, no abduction) and the metrics are unchanged. `tesaron/` is not modified.

**Signature.** `estimate_support(derive_reports, units, rules, vocab, sources, alpha_e=0.7)`:
- `derive_reports`: the `ReportRow`s of the world whose `row_id` is in `encoding.derive_ids`;
- `units`: `encoding.units`;
- `rules`, `vocab`: the context's;
- `sources`: the context's support keys, sorted.

It takes no `World` object, no truth, no base facts, no reliabilities, no support degrees and no `D_validate` row.

**Steps:**
1. **Report facts.** Each report r gives the fact f(r) = (r.polarity, r.atom).
2. **Class facts.** Every unit of a class atom with status `OBSERVED` and μ⁺ ≥ α_e gives (POS, atom). A class atom is
   an atom whose predicate starts with "c", as in `audit/v04/diagnosis.kind_of`.
3. **Evidence.** F is the set of all report facts and class facts. A fact's supply count is the number of reports that
   give it, plus 1 if it is a class fact.
4. **Conflicts.** C(X) is the set of atoms with both (POS, a) and (NEG, a) in `seminaive_eval(X, rules, vocab)`.
5. **Implicated report.** Report r is implicated iff the supply count of f(r) is 1 and C(F ∖ {f(r)}) ≠ C(F).
   - A source reports an atom at most once (SPEC §3), so every fact with supply count 1 belongs to exactly one report.
   - A faster computation is allowed only if tests show it equals this definition on development worlds.
6. **Degree.** For each source s, n_s is its number of reports in `derive_reports` and c_s the number of them that are
   implicated. Then d_s = Fraction(n_s − c_s + 1, n_s + 2), so a source with n_s = 0 gets 1/2.
7. **Output.** The support is {s: Membership(float(d_s))}. The record also holds n_s, c_s and d_s as exact fractions,
   |C(F)|, and the number of facts with supply count 1.

**Re-encoding.** `encode(world, dataclasses.replace(context, support=estimated))`. It is asserted that `selected_ids`,
`derive_ids`, `validate_ids` and the PCM fit (centers, iterations, flags) are identical to the encoding with the given
support, and that every class unit is identical. Only the relation units' degrees may differ.

## S-13. v0.5 reference worlds

`v05_world_params(seed, m)` = `dataclasses.replace(v03_world_params(seed), q_true=0.1875 * m, q_false=0.0075 * m)`.
- `v03_world_params` is unchanged (`audit/v03/worlds.py`): 8 sources, per-world reliabilities U(0.55, 0.97) from the
  same stream, overlap fraction 0.8, prototype radius 3.0.
- m is fixed by the density study S5 (`prereg/v05/PLAN.md` §3) and recorded in the pre-registration.
- World validity is v0.3's rule (`audit/v03/worldset.check_valid_v03_run`, calibration = False).

## S-14. Degrees and statements

- **Initial facts** of an encoding: `audit/v04/prestudy.fact_degrees(units, vocab, floor=0.50)`. These are the
  interface facts at 0.50, each with its unit's degree on its channel.
- **Survival degree,** computed two ways.
  - **Cut sweep:** for each distinct initial degree t, in descending order, compute the closure of the facts with
    degree ≥ t. A closure fact f gets the largest t whose closure contains it.
  - **Max–min fixpoint:**
    - s(f) = max over the ways to obtain f of the degree of that way;
    - an initial fact counts as one way, with its own degree;
    - a rule instance with head f counts as another way, with the minimum of its premises' s values;
    - iterate to the fixpoint.
  - The two must give the same map. A fact not in the 0.50 closure has s = 0.
- **Statement of an atom a:**
  - with s⁺ = s(POS, a) and s⁻ = s(NEG, a), each 0 if absent: (T, s⁺) if s⁺ > s⁻, (F, s⁻) if s⁻ > s⁺, none if they
    are equal;
  - every vocabulary atom with a statement is in the population.
- **Derived statement:** a statement of degree s on atom a is derived iff μ⁺(a) < s and μ⁻(a) < s, taking both as 0
  for an atom with no unit (a ∉ I at α = s).
- **Correctness** (test run only, never in the density study): the statement is correct iff its value equals W(a).

## S-15. What the density study may read

The density study's per-world code receives the encoding, the `D_derive` report rows, the rules, the vocabulary and the
source names. It never receives the `World`.
- World validity (S-13) is computed before that point and returns only (valid, reason, |H|).
- The study's output must pass a forbidden-key scan: no key containing "truth", "correct", "wrong", "false_",
  "reliab", "new_true", "new_false" or "error".
