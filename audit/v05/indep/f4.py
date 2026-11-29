"""F4 of v0.5: the encoding with the learned support against an independent computation (PREREG_v0.5 section 6.1).

The PCM loop and the class units are v0.3's independent implementations (audit.indep); the relation units are written again
here for an arbitrary support dict: the unit of a vocabulary atom with at least one report among the rows has mu_pos =
the largest support degree among its POS reporting sources (0.0 if none), mu_neg likewise for NEG, and the provenance = the row
ids of all its reports in ascending order. The support is the estimator's d_s (as floats) for the learned system and the
context's support for the given one; the rows are the D_derive rows (units) or the D_validate rows (validation_units).
Interface facts are compared at every level of `alphas`. No tesaron.encoder, tesaron.belnap or tesaron.decoder import.
"""

from __future__ import annotations

from audit.indep import (
    compare_class_units, compare_interface_facts, independent_fit, max_center_difference, max_mu_difference,
)

TOLERANCE = 1e-12
MAX_PROBLEMS = 5


def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def _value(x) -> float:
    return float(getattr(x, "value", x))


def relation_units_from_support(world, row_ids, vocab_atoms, support) -> dict:
    """{(pred, args): (mu_pos, mu_neg, provenance)} of the relation atoms with a report among `row_ids`."""
    row_ids = set(row_ids)
    vocab = {_key(a) for a in vocab_atoms}
    pos, neg, ids = {}, {}, {}
    for report in sorted(world.report_rows, key=lambda r: r.row_id):
        key = _key(report.atom)
        if report.row_id not in row_ids or key not in vocab:
            continue
        ids.setdefault(key, []).append(report.row_id)
        target = pos if report.polarity.name == "POS" else neg
        target.setdefault(key, []).append(_value(support[report.source]))
    return {key: (max(pos.get(key, [0.0])), max(neg.get(key, [0.0])), tuple(ids[key])) for key in sorted(ids)}


def compare_relation_units_support(world, row_ids, vocab_atoms, support, units) -> list:
    """Disagreements, as strings, between `units` (atom -> unit; the relation atoms, predicate not starting with "c") and the
    independent relation units: a missing or extra unit, a degree that is not exactly equal, a different provenance."""
    expected = relation_units_from_support(world, row_ids, vocab_atoms, support)
    found = {_key(a): u for a, u in units.items() if not a.pred.startswith("c")}
    problems = []
    for key in sorted(set(expected) | set(found)):
        if key not in found:
            problems.append(f"missing relation unit {key}")
        elif key not in expected:
            problems.append(f"extra relation unit {key}")
        else:
            u = found[key]
            got = (_value(u.mu_pos), _value(u.mu_neg), tuple(u.provenance))
            if got != expected[key]:
                problems.append(f"relation unit {key}: {got} against {expected[key]}")
    return problems


def check_f4(world, context, encoding, support, interface_facts_at, alphas) -> dict:
    """Every F4 comparison of one encoding: {"ok", "problems", "max_center_difference", "max_mu_pos_difference"}.
    `support` is {source: Membership or float}; `interface_facts_at(units, alpha)` is the system's interface (passed in so that
    this module does not import tesaron.belnap); `alphas` the levels to compare."""
    problems = []
    centers = max_center_difference(world, context, encoding.derive_ids, encoding.fit.centers)
    mu = max_mu_difference(world, context, encoding.derive_ids, encoding.fit.centers, encoding.units)
    _, iterations, converged, degenerate = independent_fit(world, context, encoding.derive_ids)
    fit = encoding.fit
    if (iterations, converged, degenerate) != (fit.n_iter, fit.converged, fit.degenerate):
        problems.append(f"PCM flags: iterations {fit.n_iter}, converged {fit.converged}, degenerate {fit.degenerate} "
                        f"against {iterations}, {converged}, {degenerate}")
    usable = converged and not degenerate
    if not centers <= TOLERANCE:
        problems.append(f"PCM centers differ by {centers}")
    if not mu <= TOLERANCE:
        problems.append(f"class-unit mu_pos differs by {mu}")
    cls = compare_class_units(world, encoding.derive_ids, len(context.eta), usable, encoding.units)  # eta has one entry per class
    rel = compare_relation_units_support(world, encoding.derive_ids, context.vocabulary, support, encoding.units)
    val = compare_relation_units_support(world, encoding.validate_ids, context.vocabulary, support,
                                         encoding.validation_units)
    iface = []
    for alpha in alphas:
        iface += compare_interface_facts(encoding.units, alpha, interface_facts_at(encoding.units, alpha))
    problems += [f"class units: {p}" for p in cls[:MAX_PROBLEMS]]
    problems += [f"relation units: {p}" for p in rel[:MAX_PROBLEMS]]
    problems += [f"validation relation units: {p}" for p in val[:MAX_PROBLEMS]]
    problems += [f"interface facts: {p}" for p in iface[:MAX_PROBLEMS]]
    return {"ok": not problems, "problems": problems, "max_center_difference": centers,
            "max_mu_pos_difference": mu}
