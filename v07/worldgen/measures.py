"""Label-free information measures M1 to M7 (S2 section 5), the local oracle (section 4.4) and the selection rule (5.5).

Nothing here takes the truth table, a correctness trial or a reliability: the measures read the system input only, the
oracle reads observed signs and observed classes, and the selection is a function of a table of means.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from worldgen import adapter

from audit.v04.diagnosis import closure_of  # noqa: E402  (path set up by the adapter)
from audit.v04.prestudy import conflict_atoms  # noqa: E402
from audit.v05.estimator import ALPHA_E, estimate_support  # noqa: E402
from audit.v06.estimate import s12_facts  # noqa: E402
from tesaron.enums import Channel, EpistemicStatus  # noqa: E402

__all__ = ["MEASURES", "TARGET_RANGES", "Selection", "degrees", "label_free_measures", "local_oracle",
           "observed_classes", "report_total", "select_configuration"]

MEASURES = ("M1", "M2", "M3", "M4", "M4a", "M5", "M6", "M6a", "M7")
TARGET_RANGES = {  # inclusive (section 5.4)
    "M1": (Fraction(104, 100), Fraction(109, 100)),
    "M2": (Fraction(89, 100), Fraction(96, 100)),
    "M3": (Fraction(12), Fraction(30)),
    "M4": (Fraction(110), Fraction(180)),
    "M4a": (Fraction(280), Fraction(460)),
    "M5": (Fraction(0), Fraction(12, 100)),
    "M6": (Fraction(3), Fraction(21)),
    "M6a": (Fraction(1), Fraction(19)),
    "M7": (Fraction(35), Fraction(105)),
}
GRID = tuple((g, J) for g in (2, 3, 4) for J in (40, 56, 72))


# ------------------------------------------------------------------------------------------------ local oracle
def observed_classes(class_units: dict, alpha: float = ALPHA_E) -> dict:
    """{entity: class predicates admitted as facts in A} from the class units."""
    out: dict = {}
    for atom in sorted(class_units):
        unit = class_units[atom]
        if unit.status is EpistemicStatus.OBSERVED and unit.mu_pos.value >= alpha:
            out.setdefault(atom.args[0], []).append(atom.pred)
    return out


def local_oracle(reports, observed: dict) -> tuple:
    """(implicated row ids sorted, conflicted atoms) of a normal world, from observed signs only.

    A topic with r0 and r1 reports is a class arrangement, one with r2, r3 and r4 a report arrangement, one with only r2
    reports an extra arrangement. `observed` = {entity: [class predicates]} with at most one class per entity.
    """
    topics: dict = {}
    for r in reports:
        family = "C" if r.atom.pred in ("r0", "r1") else "RE"
        topics.setdefault((family, r.atom.args), {}).setdefault(r.atom.pred, []).append(r)
    implicated, conflicts = [], set()
    for (family, args), by_pred in topics.items():
        if family == "C":
            (first,), (head,) = by_pred["r0"], by_pred["r1"]
            classes = observed.get(args[0], [])
            if len(classes) > 1:
                raise ValueError("the oracle covers at most one admitted class per entity")
            if not classes:
                continue
            inferred = first.polarity if classes[0] == "c0" else _opposite(first.polarity)
            if inferred != head.polarity:
                conflicts.add(head.atom)
                implicated += [first.row_id, head.row_id]
        elif "r3" in by_pred:
            (a,), (b,), (head,) = by_pred["r2"], by_pred["r3"], by_pred["r4"]
            inferred = Channel.POS if a.polarity != b.polarity else Channel.NEG  # r4 = r2 xor r3
            if inferred != head.polarity:
                conflicts.add(head.atom)
                implicated += [a.row_id, b.row_id, head.row_id]
        else:
            rows = by_pred["r2"]
            if len({r.polarity for r in rows}) == 2:
                conflicts.add(rows[0].atom)
                implicated += [r.row_id for r in rows]
    return tuple(sorted(implicated)), frozenset(conflicts)


def _opposite(channel: Channel) -> Channel:
    return Channel.NEG if channel is Channel.POS else Channel.POS


def degrees(reports, implicated, sources) -> dict:
    """d_s = (n_s - c_s + 1) / (n_s + 2), exact."""
    n = Counter(r.source for r in reports)
    hit = set(implicated)
    c = Counter(r.source for r in reports if r.row_id in hit)
    return {s: Fraction(n[s] - c[s] + 1, n[s] + 2) for s in sources}


# ------------------------------------------------------------------------------------------------ measures
def _sign(x) -> int:
    return (x > 0) - (x < 0)


def _estimate(adapted, class_units, rules, method: str) -> tuple:
    """(implicated row ids, degrees) of the estimator, by the frozen general code or by the local oracle."""
    if method == "general":
        _, record = estimate_support(adapted.reports, class_units, rules, adapted.vocabulary, adapted.sources)
        return (record["implicated_row_ids"],
                {s: record["sources"][s]["d_s"] for s in adapted.sources})
    if method != "oracle":
        raise ValueError(f"unknown method {method!r}")
    if rules:
        implicated, _ = local_oracle(adapted.reports, observed_classes(class_units))
    else:  # without rules only direct disagreement of two reports of one atom remains
        polarities: dict = {}
        for r in adapted.reports:
            polarities.setdefault(r.atom, set()).add(r.polarity)
        implicated = tuple(sorted(r.row_id for r in adapted.reports if len(polarities[r.atom]) == 2))
    return implicated, degrees(adapted.reports, implicated, adapted.sources)


def label_free_measures(system_input, *, method: str = "general", adapted=None) -> dict:
    """{name: int or Fraction} with M1..M7, M7a and M7b of one world.

    method="general" runs the frozen estimator (three closures-with-removal, slow); "oracle" uses the local oracle, which
    holds for the normal eight-rule theory only. Conflict sets and closures are computed by the frozen evaluator in both.
    """
    adapted = adapter.adapt(system_input) if adapted is None else adapted
    reports, rules, vocab = adapted.reports, adapted.rules, adapted.vocabulary
    reporters: dict = {}
    supply: Counter = Counter()
    for r in reports:
        reporters.setdefault(r.atom, set()).add(r.source)
        supply[(r.polarity, r.atom)] += 1

    facts = s12_facts(reports, adapted.class_units)
    closure = closure_of(facts, rules, vocab)
    free_facts = s12_facts(reports, {})
    free_closure = closure_of(free_facts, rules, vocab)
    c0, c1, c_free = conflict_atoms(facts), conflict_atoms(closure), conflict_atoms(free_closure)

    full, d1 = _estimate(adapted, adapted.class_units, rules, method)
    no_rules, d0 = _estimate(adapted, adapted.class_units, (), method)
    no_class, _ = _estimate(adapted, {}, rules, method)

    pairs = [(s, t) for i, s in enumerate(adapted.sources) for t in adapted.sources[i + 1:]]
    orders = [(_sign(d0[s] - d0[t]), _sign(d1[s] - d1[t])) for s, t in pairs]

    def relation_statements(cl):
        return {f for f in cl if f[1].pred.startswith("r")}

    return {
        "M1": Fraction(sum(len(v) for v in reporters.values()), len(reporters)),
        "M2": Fraction(sum(supply[(r.polarity, r.atom)] == 1 for r in reports), len(reports)),
        "M3": len(c0),
        "M4": len(c1 - c0),
        "M4a": len(set(full) - set(no_rules)),
        "M5": Fraction(sum(d1[s] == d1[t] for s, t in pairs), len(pairs)),
        "M6": sum(a != b for a, b in orders),
        "M6a": sum(a * b == -1 for a, b in orders),
        "M7": len(c1 - c_free),
        "M7a": len(set(full) - set(no_class)),
        "M7b": len(relation_statements(closure) - relation_statements(free_closure)),
    }


# ------------------------------------------------------------------------------------------------ selection
@dataclass(frozen=True)
class Selection:
    chosen: tuple | None  # (g, J), or None: stop the setup and publish `failures`
    key: tuple | None  # the decision tuple of the chosen candidate
    failures: dict  # {(g, J): (names of the measures outside their range)}


def report_total(g: int, J: int) -> int:
    return 112 * g + 576 + J


def select_configuration(means: dict) -> Selection:
    """Section 5.5 on {(g, J): {measure: exact mean}} for the nine candidates."""
    if set(means) != set(GRID):
        raise ValueError("a mean for each of the nine candidates is required")
    failures, keys = {}, {}
    for candidate in GRID:
        row = means[candidate]
        if any(isinstance(row[m], float) for m in MEASURES):
            raise TypeError("means must be exact (int or Fraction)")
        outside = tuple(m for m in MEASURES if not TARGET_RANGES[m][0] <= row[m] <= TARGET_RANGES[m][1])
        failures[candidate] = outside
        if not outside:
            g, J = candidate
            keys[candidate] = (report_total(g, J), abs(Fraction(row["M7"]) - Fraction(row["M4"]) / 2),
                               abs(Fraction(row["M3"]) - 20), g, J)
    if not keys:
        return Selection(None, None, failures)
    chosen = min(keys, key=keys.get)
    return Selection(chosen, keys[chosen], failures)
