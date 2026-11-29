"""The per-world pipeline of v0.5 (SPEC_v0.5 S-12 to S-14, PREREG_v0.5 sections 3 and 6).

Two phases with a hard boundary:

  `build_work` (no correctness): D_derive reports, the estimator, the re-encoding, the survival maps and the statements of the
      learned system, the given system and arm C's system, and the sizes (band sizes, definedness) of every arm. It takes the
      world only to list the D_derive rows and to re-encode; it never reads the world's truth, base facts or reliabilities. The
      given support it needs is `context.support`, which is legitimate input of the given system.
  `correctness_of` / `world_result` (needs a truth function): the correctness flags, the band errors, the outcomes of T-2, of
      every arm and of NT2, the pooled counts and the Spearman value. Only the test runner calls them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v05 import statements as S
from audit.v05 import t2
from audit.v05.estimator import derive_reports_of, estimate_support, reencode
from audit.v05.runner import arms as A
from audit.v05.runner import twin as TW

SYSTEMS = ("learned", "given", "learned_c")


@dataclass
class SystemData:
    """One system's encoding, survival map and statements."""
    encoding: object
    survival: dict
    statements: list
    degrees: list = field(default_factory=list)

    @staticmethod
    def of(encoding, context) -> "SystemData":
        degrees = S.initial_degrees(encoding.units, context.vocabulary)
        survival = S.survival_degrees(degrees, context.rules, context.vocabulary, check_equal=True)
        stm = S.statements_from_survival(survival, encoding.units)
        return SystemData(encoding, survival, stm, [s.degree for s in stm])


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
    systems: dict  # name -> SystemData, for the names in SYSTEMS


def without_class_units(units: dict) -> dict:
    """The units with the class units removed (arm C's estimator input)."""
    return {a: u for a, u in units.items() if kind_of(a) != KIND_CLS}


def build_work(world, context, enc_given) -> Work:
    """Phase A of one valid world. `enc_given` is the given system's encoding (the context's support)."""
    reports = derive_reports_of(world, enc_given)
    sources = sorted(context.support)
    support, record = estimate_support(reports, enc_given.units, context.rules, context.vocabulary, sources)
    enc_learned = reencode(world, context, enc_given, support)
    support_c, record_c = estimate_support(reports, without_class_units(enc_given.units), context.rules, context.vocabulary,
                                           sources)
    enc_c = reencode(world, context, enc_given, support_c)
    systems = {"learned": SystemData.of(enc_learned, context), "given": SystemData.of(enc_given, context),
               "learned_c": SystemData.of(enc_c, context)}
    return Work(world, context, tuple(reports), support, record, support_c, record_c, systems)


def size_document(work: Work) -> dict:
    """Band sizes and definedness of every arm and of NT2 (degrees only): the content of the development output."""
    learned, given, learned_c = (work.systems[n] for n in SYSTEMS)
    return {
        "learned": {"n_statements": len(learned.statements), "arms": A.system_sizes(learned.statements)},
        "given": {"n_statements": len(given.statements), "arms": A.system_sizes(given.statements)},
        "learned_c": {"n_statements": len(learned_c.statements), "T2": A.system_sizes(learned_c.statements)["T2"]},
        "nt2": TW.twin_size_record(learned.degrees),
    }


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


def world_result(work: Work, truth_fn) -> dict:
    """The result of one world (needs the truth function): the content of PER_WORLD.json for this world."""
    out = {"sources": source_json(work.record), "sources_c": source_json(work.record_c)}
    counts = {}
    for name in ("learned", "given"):
        sd = work.systems[name]
        flags = correctness_of(sd.statements, truth_fn)
        outcomes = A.system_outcomes(sd.statements, flags)
        bands = A.bands_b(sd.degrees, 3)
        out[name] = {"statements": statement_json(sd.statements, flags, bands), "t2": outcomes["T2"],
                     "arms": {k: outcomes[k] for k in A.SIDE_ARMS}}
        counts[name] = A.pooled_band_counts(sd.degrees, flags)
        if name == "learned":
            out["nt2"] = TW.twin_outcome(sd.degrees, flags)
    sd = work.systems["learned_c"]
    out["learned_c"] = {"t2": A.band_outcome(sd.degrees, correctness_of(sd.statements, truth_fn), 3, t2.TOLERANCE)}
    out["counts"] = counts
    out["spearman"] = spearman_of(work)
    return out
