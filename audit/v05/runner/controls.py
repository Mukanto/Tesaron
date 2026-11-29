"""The fidelity controls F1, F2, F4 and F5 of v0.5 on one world (PREREG_v0.5 section 6.1). F3 runs after the run.

F1  the estimator's n_s, c_s, d_s and implicated row ids against the brute-force definition (audit.v05.indep.f1);
F2  the survival map, statements and bands of the learned and the given system against the max-min fixpoint over the
    brute-force closure (audit.v05.indep.f2);
F4  the PCM fit, class units, relation units (mu = max of the support over the reporting sources) and interface facts of the
    learned and the given encoding against v0.3's independent loop and the new relation-unit recomputation (audit.v05.indep.f4);
F5  the unchanged decoder at (alpha, k = 0) against Belnap.from_channels(s+ >= alpha, s- >= alpha) on every vocabulary atom, for
    alpha in 0.95, 0.90, ..., 0.50, for every distinct initial degree t >= 0.50 of the system and for the next double above each such
    t (`math.nextafter(t, 2.0)`, R1-8), both systems (this module may use the decoder: F5 is about the decoder).

None of them takes a truth function or reads the world's truth. A disagreement is returned, never raised here.
"""

from __future__ import annotations

import math
from dataclasses import replace

from audit.checks import ALPHAS
from audit.v05 import t2
from audit.v05.indep import check_f4, compare_estimate, compare_system, independent_estimate
from audit.v05.runner.pipeline import Work
from audit.v05.runner.variants import class_units_of
from tesaron.belnap import interface_facts
from tesaron.enums import Belnap, Channel
from tesaron.pipeline import decode_encoding

MAX_DETAIL = 3


def f1_check(work: Work) -> tuple:
    ctx = work.context
    got = independent_estimate(work.reports, class_units_of(work.systems["given"].encoding.units), ctx.rules, ctx.vocabulary,
                               work.world.entities, sorted(ctx.support))
    problems = compare_estimate(got, work.record)
    return not problems, "; ".join(problems[:MAX_DETAIL])


def f2_check(work: Work) -> tuple:
    ctx = work.context
    problems = []
    for name in ("learned", "given"):
        sd = work.systems[name]
        bands = t2.bands_of(sd.degrees)
        problems += [f"{name}: {p}" for p in compare_system(sd.encoding.units, ctx.rules, ctx.vocabulary,
                                                             work.world.entities, sd.survival, sd.statements, bands)]
    return not problems, "; ".join(problems[:MAX_DETAIL])


def f4_check(work: Work) -> tuple:
    ctx = work.context
    problems = []
    supports = {"learned": work.support, "given": ctx.support}
    for name in ("learned", "given"):
        res = check_f4(work.world, ctx, work.systems[name].encoding, supports[name], interface_facts, ALPHAS)
        problems += [f"{name}: {p}" for p in res["problems"]]
    return not problems, "; ".join(problems[:MAX_DETAIL])


def f5_levels(initial: dict) -> list:
    """The thresholds F5 decodes at for one system: the grid, every distinct initial degree t >= 0.50 and the next double above each
    such t, each once, in this order."""
    ts = sorted(set(initial.values()))
    seen, out = set(), []
    for alpha in (*ALPHAS, *ts, *(math.nextafter(t, 2.0) for t in ts)):
        if alpha not in seen:
            seen.add(alpha)
            out.append(alpha)
    return out


def f5_check(work: Work) -> tuple:
    ctx = work.context
    vocab = sorted(ctx.vocabulary)
    problems = []
    for name in ("learned", "given"):
        sd = work.systems[name]
        for alpha in f5_levels(sd.initial):
            out = decode_encoding(replace(ctx, alpha=alpha, k_abduction=0), sd.encoding)
            for atom in vocab:
                expected = Belnap.from_channels(sd.survival.get((Channel.POS, atom), 0.0) >= alpha,
                                                sd.survival.get((Channel.NEG, atom), 0.0) >= alpha)
                if out.verdict(atom) != expected:
                    problems.append(f"{name} alpha={alpha} {atom}: decoder {out.verdict(atom)} against {expected}")
                    break
    return not problems, "; ".join(problems[:MAX_DETAIL])


CONTROLS = {"F1": f1_check, "F2": f2_check, "F4": f4_check, "F5": f5_check}


def run_controls(work: Work, names=tuple(CONTROLS)) -> dict:
    """{"F1": (ok, detail), ...} for the requested controls."""
    return {name: CONTROLS[name](work) for name in names}
