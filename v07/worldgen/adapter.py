"""From a system input (either version) to the frozen package's types, read-only use of `E:\\Claude Projects\\Tesaron`.

Class units come from the frozen encoder as in `audit/v06`: `encode_from_rows` with every feature row in D_derive, then
`audit.v06.units.class_units`. The report rows are withheld from that call, so no source degree is needed or used.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from types import SimpleNamespace

from worldgen import serialize as ser

FROZEN_REPOSITORY = os.environ.get("TESARON_FROZEN", r"E:\Claude Projects\Tesaron")
sys.dont_write_bytecode = True
if FROZEN_REPOSITORY not in sys.path:
    sys.path.append(FROZEN_REPOSITORY)

from audit.v06.units import class_units as _class_units  # noqa: E402
from tesaron.atoms import Atom, build_vocabulary, class_pred, entity_names, relation_pred  # noqa: E402
from tesaron.decoder.datalog import Literal, Rule  # noqa: E402
from tesaron.encoder.context import Context  # noqa: E402
from tesaron.encoder.core import encode_from_rows  # noqa: E402
from tesaron.enums import Channel  # noqa: E402
from tesaron.worlds.generator import FeatureRow, ReportRow  # noqa: E402

__all__ = ["Adapted", "adapt", "atom", "class_units_of", "rules_of"]

SOURCES = tuple(ser.source_str(s) for s in range(8))


@dataclass(frozen=True)
class Adapted:
    entities: tuple
    sources: tuple
    vocabulary: frozenset
    rules: tuple
    reports: tuple  # frozen ReportRow, in report order
    class_units: dict  # {Atom: MeaningUnit}
    fit: object  # the frozen PCMFit


def atom(a: ser.AtomId) -> Atom:
    pred = class_pred(a.index) if a.family == ser.CLASS else relation_pred(a.index)
    return Atom(pred, tuple(ser.entity_str(x) for x in a.args))


def _channel(polarity: str) -> Channel:
    return {ser.POS: Channel.POS, ser.NEG: Channel.NEG}[polarity]


def _literal(literal: ser.LiteralRec) -> Literal:
    pred = class_pred(literal.index) if literal.family == ser.CLASS else relation_pred(literal.index)
    return Literal(pred, literal.variables, _channel(literal.polarity))


def rules_of(rules) -> tuple:
    return tuple(Rule(f"g{n:02d}", _literal(r.head), tuple(_literal(b) for b in r.body))
                 for n, r in enumerate(rules, start=1))


def class_units_of(features, prototypes_quarters, sigma_quarters: int, entities, vocabulary, rules) -> tuple:
    """(class units, PCM fit) fitted to all feature rows: bandwidth 2 sigma^2, m = 2, tol 1e-6, 1,000 iterations."""
    rows = tuple(FeatureRow(r.id, ser.entity_str(r.entity), tuple(q / 4 for q in r.quarters)) for r in features)
    sigma = sigma_quarters / 4
    context = Context(
        entities=entities, vocabulary=vocabulary,
        prototypes=tuple(tuple(q / 4 for q in p) for p in prototypes_quarters),
        eta=tuple(2.0 * sigma**2 for _ in prototypes_quarters), m=2.0, max_iter=1000, tol=1e-6, support={},
        rules=rules, alpha=0.7, k_abduction=5, sampling_ratio=1.0, derive_fraction=1.0, encoder_seed=0,
        epsilon_band=0.05,
    )
    world = SimpleNamespace(feature_rows=rows, report_rows=())
    encoding = encode_from_rows(world, context, [r.row_id for r in rows], [])
    return _class_units(encoding), encoding.fit


def adapt(system_input) -> Adapted:
    """Everything the frozen functions need, from the system input alone."""
    n_entities = 1 + max(r.entity for r in system_input.features)
    entities = entity_names(n_entities)
    predicates = [r.atom.index for r in system_input.reports]
    for rule in system_input.rules:
        predicates += [lit.index for lit in (rule.head, *rule.body) if lit.family == ser.RELATION]
    vocabulary = build_vocabulary(entities, len(system_input.prototypes_quarters), 1 + max(predicates))
    rules = rules_of(system_input.rules)
    units, fit = class_units_of(system_input.features, system_input.prototypes_quarters, system_input.sigma_quarters,
                                entities, vocabulary, rules)
    reports = tuple(ReportRow(r.id, ser.source_str(r.source), atom(r.atom), _channel(r.polarity))
                    for r in system_input.reports)
    return Adapted(entities, SOURCES, vocabulary, rules, reports, units, fit)
