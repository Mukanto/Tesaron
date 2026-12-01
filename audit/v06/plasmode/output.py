"""The single output layer of the sealed plasmode: the key allowlist, the one writer, and the progress counters.

The open outputs only (PLAN D5, "Decided (author, 2026-12-01): the plasmode runs sealed", both "Extended" notes): N_H1, N_joint,
N0; per-N curves (successes, n, p_hat, Wilson bound) for the H1-only scenario (R1), the joint scenario at 1x and 2x SD (R1 and
R1 and R3), the opportunity-conditional blame null K0 (R1 and R1 and R3) and the H1 boundary HB (R1); flags per scenario and target
(target_reached, calibration_valid, calibration_precise, verified); reachable_H1_target, reachable_H3_target; auc_s_prime_valid;
the monotone-within-Monte-Carlo-error booleans; sizes, seeds, timing, versions. NEVER kappa, lambda_T, pi, an AUC mean, the
reference centre of the variance stress, the final calibration bank size or any calibration history: the allowlist has no key
for them, and `audit.v06.allowlist` additionally refuses lists of non-numbers and strings that look like an identity.

This is the only sealed module that prints or writes: `write_output` (validate, then write a NEW file) and `progress` / `stop`
(constant labels and integers only).
"""

from __future__ import annotations

import sys

from audit.v04.diagnosis import write_json_new
from audit.v06.allowlist import OutputRefused, validate

__all__ = ["ALLOWED_KEYS", "CONSTANT_STRINGS", "K0_LABEL", "S_ARM", "OutputRefused", "progress", "stop", "validate_output", "write_output"]

ALLOWED_KEYS = frozenset({
    "study", "quick", "sealed", "world_m", "omega", "n_folds", "n_worlds", "sizes", "calibration_bank_start", "calibration_bank_max", "tolerance_h1", "tolerance_h3",
    "power_bank_draws",
    "n_perm", "experiments_per_N", "grid_N", "seeds", "calibration_base", "power_base", "experiment_base", "world_base",
    "enc_base", "split_base", "flags", "J", "H", "h1", "h3", "target_reached", "calibration_valid", "calibration_precise",
    "verified", "reachable_H1_target", "reachable_H3_target", "auc_s_prime_valid", "N", "N_H1", "N_joint", "N0", "status",
    "curves", "J1x", "J2x", "K0", "HB", "R1", "R1R3", "successes", "n", "p_hat", "lcb", "monotone_within_mc", "timing",
    "build", "calibration", "power_banks", "experiments", "runtime_seconds", "python", "numpy", "scenarios_run",
    "lcb_threshold", "decision_rule", "h3_unreachable_side", "k0_status", "k0_label", "k0_screen", "upper", "pass", "s_arm",
})

K0_LABEL = ("rejection behaviour in the opportunity-conditional kappa = 0 reference scenario; not the type-I error of the exact H3 null; "
            "not evidence for the R1-2 null family")
S_ARM = "within-pair, 16 enumerated permutations incl. identity"
CONSTANT_STRINGS = frozenset({K0_LABEL, S_ARM})  # exact strings the allowlist accepts although they exceed the string length limit

_LABELS = frozenset({"worlds built", "calibration evaluations", "power bank draws", "experiments (N values)", "phase done"})
_STOPS = {
    "quick_path": "refusing: --quick must not write into prereg/ or run/",
    "exists": "refusing: the output file already exists; the runner never overwrites its output",
    "failed": "STOP: the sealed plasmode failed a check; nothing was written",
    "refused": "STOP: the output layer refused the document; nothing was written",
}


def validate_output(doc) -> None:
    """Raises OutputRefused unless every key (at any depth) is allowlisted, every list holds only numbers and no string looks
    like an atom, a row id, an entity or a source name."""
    validate(doc, ALLOWED_KEYS, CONSTANT_STRINGS)


def write_output(path, doc) -> None:
    """Validate, then write a new file (never overwrites)."""
    validate_output(doc)
    write_json_new(path, doc)


def progress(label: str, done: int, total: int) -> None:
    """A progress counter on stderr: a constant label and two integers."""
    if isinstance(done, bool) or isinstance(total, bool) or not isinstance(done, int) or not isinstance(total, int):
        raise TypeError("progress takes integers")
    if label not in _LABELS:
        raise ValueError("unknown progress label")
    print(f"{label}: {done}" + (f" of {total}" if total else ""), file=sys.stderr, flush=True)


_ERROR_NAMES = frozenset({
    "PlasmodeError", "WorldIneligible", "CompiledMismatch", "InvariantViolation", "WorldSetError", "WorldGenerationError",
    "StudyCheckError", "ValueError", "TypeError", "KeyError", "IndexError", "ZeroDivisionError", "FloatingPointError",
    "MemoryError", "RuntimeError", "AssertionError", "BrokenProcessPool", "OSError",
})


def stop(kind: str, error_name: str | None = None) -> None:
    """The refusal line of the CLI: a constant message selected by `kind`; for a failure, optionally the exception's class name
    (a code identifier from a fixed list, "other" otherwise; never the exception's message, which could carry a value)."""
    if kind not in _STOPS:
        raise ValueError("unknown stop kind")
    line = _STOPS[kind]
    if error_name is not None:
        line = f"{line} ({error_name if error_name in _ERROR_NAMES else 'other'})"
    print(line, file=sys.stderr, flush=True)
