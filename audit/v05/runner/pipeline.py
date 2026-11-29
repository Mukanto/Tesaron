"""The per-world pipeline of v0.5 (SPEC_v0.5 S-12 to S-14, PREREG_v0.5 sections 3 and 6).

Two phases with a hard boundary:

  `build_work` (no correctness): D_derive reports, the estimator, the re-encoding, the survival maps and the statements of the
      learned system, the given system and arm C's system, and the sizes (band sizes, definedness) of every arm. It takes the
      world only to list the D_derive rows and to re-encode; it never reads the world's truth, base facts or reliabilities. The
      given support it needs is `context.support`, which is legitimate input of the given system.
  `correctness_of` / `world_result` (needs a truth function): the correctness flags, the band errors, the outcomes of T-2, of
      every arm and of NT2, the flat-profile probabilities, the pooled counts and the Spearman value. Only the test runner calls them.

Draft 3 (blind review 1): the estimator receives only the class units of the encoding (R1-18); the systems of arms S (20 permuted
supports) and O (a degree per report) are built from the D_derive rows by `audit.v05.runner.variants`; arm M1
is the same world and encoder seeds at m = 1 (`build_m1`); per system the numbers of contested statements and of atoms lost to ties
are truth-free counts of `build_work`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from fractions import Fraction

from audit.v05 import statements as S
from audit.v05 import t2
from audit.v05.estimator import derive_reports_of, estimate_support, reencode
from audit.v05.runner import arms as A
from audit.v05.runner import twin as TW
from audit.v05.runner import variants as V
from tesaron.worlds import WorldGenerationError

SYSTEMS = ("learned", "given", "learned_c")
ARM_SYSTEMS = ("o",)  # arm O; arm S has 20 systems per world (Work.s_systems)
M1_DENSITY = 1  # arm M1: the same seeds at m = 1


@dataclass
class SystemData:
    """One system's units, survival map and statements. `encoding` is None for the systems built from units (arms S, E, O)."""
    encoding: object
    survival: dict
    statements: list
    degrees: list = field(default_factory=list)
    units: dict = field(default_factory=dict)
    initial: dict = field(default_factory=dict)  # {fact: degree} of the initial facts with degree >= 0.50
    counts: dict = field(default_factory=dict)  # {"n_contested", "n_lost_to_ties"} (PREREG 3.1)

    @staticmethod
    def from_units(units, context, encoding=None) -> "SystemData":
        initial = S.initial_degrees(units, context.vocabulary)
        survival = S.survival_degrees(initial, context.rules, context.vocabulary, check_equal=True)
        stm = S.statements_from_survival(survival, units)
        return SystemData(encoding, survival, stm, [s.degree for s in stm], units, initial, V.statement_counts(survival))

    @staticmethod
    def of(encoding, context) -> "SystemData":
        return SystemData.from_units(encoding.units, context, encoding)


@dataclass
class M1Work:
    """Arm M1 of one test world: the same world and encoder seeds at m = 1 (no correctness)."""
    valid: bool
    reason: str  # "" if valid, else the reason of D5 (or "generator_failed")
    world: object  # the m = 1 world (None if it is not valid)
    learned: object  # SystemData or None
    given: object


@dataclass
class Work:
    """Everything a world gives before any correctness is computed."""
    world: object
    context: object
    reports: tuple
    support: dict  # learned: {source: Membership}
    record: dict
    support_c: dict  # arm C: the estimator without class facts
    record_c: dict
    systems: dict  # name -> SystemData, for the names in SYSTEMS and ARM_SYSTEMS
    permutations: list = field(default_factory=list)  # arm S: the 20 permutations of the 8 source indices
    s_systems: list = field(default_factory=list)  # arm S: one SystemData per permutation
    m1: object = None  # M1Work or None


def build_m1(world_seed: int, enc_seed: int, build, valid, m: float = M1_DENSITY) -> M1Work:
    """Arm M1 (PREREG 3.4): the world and encoder seeds of a test world at m = 1. `build(world_seed, enc_seed, m)` returns
    (world, context, given encoding) and `valid(world, context, encoding)` is D5; an invalid world (or a generator failure) is
    UNDEFINED in the arm. No fidelity control is run on it. The estimator receives the class units only."""
    try:
        world, ctx, enc = build(world_seed, enc_seed, m)
    except WorldGenerationError:
        return M1Work(False, "generator_failed", None, None, None)
    ok, reason, _ = valid(world, ctx, enc)
    if not ok:
        return M1Work(False, reason, None, None, None)
    reports = derive_reports_of(world, enc)
    support, _ = estimate_support(reports, V.class_units_of(enc.units), ctx.rules, ctx.vocabulary, sorted(ctx.support))
    return M1Work(True, "", world, SystemData.of(reencode(world, ctx, enc, support), ctx), SystemData.of(enc, ctx))


def build_work(world, context, enc_given, *, draw: int, sd, m1: M1Work | None = None) -> Work:
    """Phase A of one valid world. `enc_given` is the given system's encoding (the context's support); `draw` is the world's draw
    index and `sd` the run's seeder (arm S's permutations come from `sd("perm", 20 draw + k)`)."""
    reports = derive_reports_of(world, enc_given)
    sources = sorted(context.support)
    class_units = V.class_units_of(enc_given.units)  # S-12 reads nothing else from the encoding (R1-18)
    support, record = estimate_support(reports, class_units, context.rules, context.vocabulary, sources)
    enc_learned = reencode(world, context, enc_given, support)
    support_c, record_c = estimate_support(reports, {}, context.rules, context.vocabulary, sources)  # arm C: no class facts
    enc_c = reencode(world, context, enc_given, support_c)
    systems = {"learned": SystemData.of(enc_learned, context), "given": SystemData.of(enc_given, context),
               "learned_c": SystemData.of(enc_c, context)}
    d_s = {s: record["sources"][s]["d_s"] for s in sources}
    vocab = context.vocabulary

    def variant(degree_of) -> SystemData:
        return SystemData.from_units(V.system_units(enc_given.units, reports, degree_of, vocab), context)

    perms = V.permutations_of(sd, draw, len(sources))
    s_systems = []
    for perm in perms:
        sup = V.permuted_support(sources, d_s, perm)
        s_systems.append(variant(lambda r, sup=sup: sup[r.source]))
    blame = V.own_blame_degrees(reports, record)
    systems["o"] = variant(lambda r: blame[r.row_id])
    return Work(world, context, tuple(reports), support, record, support_c, record_c, systems, perms, s_systems, m1)


def size_document(work: Work) -> dict:
    """Band sizes and definedness of every arm and of NT2 (degrees only), the counts of contested statements and of atoms lost to
    ties, and the sizes of arms S, O and M1: the content of the development output. No correctness."""
    learned, given, learned_c = (work.systems[n] for n in SYSTEMS)
    s_sizes = [A.size_record(sd.degrees, 3) for sd in work.s_systems]
    m1 = work.m1
    out = {
        "learned": {"n_statements": len(learned.statements), "arms": A.system_sizes(learned.statements)},
        "given": {"n_statements": len(given.statements), "arms": A.system_sizes(given.statements)},
        "learned_c": {"n_statements": len(learned_c.statements), "T2": A.system_sizes(learned_c.statements)["T2"]},
        "nt2": TW.twin_size_record(learned.degrees),
        "arm_s": {"n_permutations": len(s_sizes), "n_defined": sum(1 for r in s_sizes if r["defined"])},
        "arm_o": A.size_record(work.systems["o"].degrees, 3),
        "contested": {"learned": dict(learned.counts), "given": dict(given.counts)},
    }
    if m1 is not None:
        out["m1"] = {"valid": m1.valid, "reason": m1.reason,
                     "learned": A.size_record(m1.learned.degrees, 3) if m1.valid else None,
                     "given": A.size_record(m1.given.degrees, 3) if m1.valid else None}
    return out


# ============================================================================================ phase B (correctness)
def correctness_of(statements: list, truth_fn) -> list:
    """flags[i] = True iff statement i equals the world's value of its atom (S-14)."""
    return [S.correct(s.value, truth_fn, s.atom) for s in statements]


def spearman_of(work: Work):
    """Spearman correlation between the learned d_s and the true reliabilities (the given support's values), over the sources in
    sorted order; None if either is constant."""
    sources = sorted(work.context.support)
    xs = [work.record["sources"][s]["d_s"] for s in sources]
    ys = [work.context.support[s].value for s in sources]
    return A.spearman(xs, ys)


def statement_json(statements: list, flags: list, bands: list) -> dict:
    """{atom: {"value", "degree" (repr), "derived", "band", "correct"}} of one system (F3's schema)."""
    return {str(s.atom): {"value": s.value.name, "degree": repr(s.degree), "derived": s.derived, "band": b, "correct": ok}
            for s, ok, b in zip(statements, flags, bands)}


def source_json(record: dict) -> dict:
    return {s: {"n_s": v["n_s"], "c_s": v["c_s"], "d_s": v["d_s"]} for s, v in record["sources"].items()}


def flat_profile_of(outcome: dict):
    """P_w (an exact Fraction) of the flat-profile benchmark for a defined outcome, None if T-2 is undefined in the world: the band
    sizes and the number of wrong statements W = the sum over the bands of the error times the band size."""
    if not outcome["defined"]:
        return None
    wrong = sum(e * n for e, n in zip(outcome["errors"], outcome["band_sizes"]))
    assert wrong.denominator == 1
    return A.flat_profile_probability(outcome["band_sizes"], int(wrong), t2.TOLERANCE)


def outcome_of(system: SystemData, truth_fn) -> dict:
    """T-2's outcome (3 bands, tolerance 1/20) of one system's statements."""
    return A.band_outcome(system.degrees, correctness_of(system.statements, truth_fn), 3, t2.TOLERANCE)


def m1_result(m1: M1Work, truth_fn) -> dict:
    """Arm M1 of one world: validity at m = 1 and, if valid, the learned and the given system's T-2 outcomes (with their band sizes);
    UNDEFINED with the reason otherwise."""
    if not m1.valid:
        undefined = {"outcome": A.UNDEFINED}
        return {"valid": False, "reason": m1.reason, "learned": dict(undefined), "given": dict(undefined)}
    return {"valid": True, "reason": "", "learned": outcome_of(m1.learned, truth_fn), "given": outcome_of(m1.given, truth_fn)}


def world_result(work: Work, truth_fn, m1_truth_fn=None) -> dict:
    """The result of one world (needs the truth function): the content of PER_WORLD.json for this world. `m1_truth_fn` is the truth
    function of the world at m = 1 (needed iff arm M1's world is valid)."""
    out = {"sources": source_json(work.record), "sources_c": source_json(work.record_c)}
    counts, flat = {}, {}
    for name in ("learned", "given"):
        sd = work.systems[name]
        flags = correctness_of(sd.statements, truth_fn)
        outcomes = A.system_outcomes(sd.statements, flags)
        bands = A.bands_b(sd.degrees, 3)
        out[name] = {"statements": statement_json(sd.statements, flags, bands), "t2": outcomes["T2"],
                     "arms": {k: outcomes[k] for k in A.SIDE_ARMS}}
        counts[name] = A.pooled_band_counts(sd.degrees, flags)
        flat[name] = flat_profile_of(outcomes["T2"])
        if name == "learned":
            out["nt2"] = TW.twin_outcome(sd.degrees, flags)
    sd = work.systems["learned_c"]
    out["learned_c"] = {"t2": A.band_outcome(sd.degrees, correctness_of(sd.statements, truth_fn), 3, t2.TOLERANCE)}
    s_outcomes = [outcome_of(sd, truth_fn)["outcome"] for sd in work.s_systems]
    out["arm_s"] = {"outcomes": s_outcomes, "h": Fraction(sum(1 for o in s_outcomes if o == A.HOLDS), len(s_outcomes))}
    out["arm_o"] = outcome_of(work.systems["o"], truth_fn)
    out["flat_profile"] = {k: None if v is None else repr(A.exact_double(v)) for k, v in flat.items()}  # F3's form
    out["flat_exact"] = flat  # the exact fractions the verdict table sums (not an F3 field)
    if work.m1 is None:
        raise ValueError("arm M1 needs the world at m = 1 (build_m1)")
    out["m1"] = m1_result(work.m1, m1_truth_fn)
    out["contested"] = {name: dict(work.systems[name].counts) for name in ("learned", "given")}
    out["counts"] = counts
    out["spearman"] = spearman_of(work)
    return out
