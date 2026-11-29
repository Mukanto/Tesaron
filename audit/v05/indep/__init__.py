"""Independent implementations for the v0.5 fidelity controls F1, F2 and F4 (PREREG_v0.5 section 6.1).

Nothing in this package imports tesaron.decoder, tesaron.encoder or tesaron.belnap, nor any module of audit.v05 that does
(the stage-1 estimator, statements and bands). It uses v0.3's brute-force closure and PCM loop (audit.indep) and plain
loops. Facts are tuples (channel name, pred, args); atoms are read by attribute (pred, args), units by .mu_pos.value,
.mu_neg.value and .status.name.
"""

from audit.v05.indep.f1 import compare_estimate, independent_estimate
from audit.v05.indep.f2 import (
    compare_system, independent_bands, independent_initial_degrees, independent_statements, independent_survival,
)
from audit.v05.indep.f4 import check_f4, compare_relation_units_support, relation_units_from_support

__all__ = [
    "check_f4", "compare_estimate", "compare_relation_units_support", "compare_system", "independent_bands",
    "independent_estimate", "independent_initial_degrees", "independent_statements", "independent_survival",
    "relation_units_from_support",
]
