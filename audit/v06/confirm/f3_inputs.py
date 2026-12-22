"""The inputs of the post-run recomputation (PREREG_v0.6 section 6.1 and 8 step 13; part 3c-2 B, B-K1 and B-K2): the files of `F3_INPUTS/`, in the
format of `audit/v06/f3/INSTRUCTIONS_F3.md` section 3, from the run's `PrimaryResult`.

    F3_INPUTS/MANIFEST.json     {"format": "tesaron-v0.6-prr-inputs-1", "files": {file name: SHA-256}} for every other file
    F3_INPUTS/RUN.json          the constants of the run, taken from the run's own objects (never literals)
    F3_INPUTS/attempt_NN.json   one per attempt made, 00 ... contiguous; status, and for a valid attempt the world's inputs
    F3_INPUTS/BOOTSTRAP.json    the index array `primary.analyze` used (only with `n_required` selected worlds), with its provenance

The trust boundary (P3, P4). The files hold the run's given inputs and nothing the recomputation derives: the generation and validity status of
the attempt (`stage_status`), the sources, the vocabulary, the rules, the `D_derive` report rows, the class units of the shared PCM fit, the complete
truth map (B-K1: the label of the POS claim of every vocabulary atom, read through the reader of the fold labels; it is the input from which the
labels of the evaluation sets, and so eligibility, are recomputed), the raw split permutation of the attempt and the raw bootstrap array, both with
their provenance. Never an eligibility status (beyond `stage_status`), a universe, a group, a score, an AUC, a macro, M_w, a statistic, a decision or
a selection. Every file's key set is the instructions' whitelist.

The split permutation (B-K2; `folds.py` is unchanged): the raw array is drawn again from the attempt's split seed, which rebuilds the whole PCG64
state, with the call `folds.split_relation_atoms_balanced` makes on the same input, `np.random.Generator(np.random.PCG64(seed)).permutation(n)`, n the
number of relation atoms (sorted as in `folds.py`, kind != class). A new generator is created for it: no other generator is touched. The assignment
this array gives (the atom at position j of the permuted sorted order gets fold j mod F) must equal the one recorded in the world record; a mismatch
raises. The bootstrap array is the very array `primary.analyze` computed once and used, kept in the primary result; it is never regenerated.

No module of the truth path is imported here: neither `confirm.seal`, nor `audit.v06.sealed_labels`, nor `confirm.access`, nor `confirm.runner`.
"""

from __future__ import annotations

import numpy as np

from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v06 import estimate as EST
from audit.v06.confirm import bootstrap as BOOT
from audit.v06.confirm.package import canonical_bytes, sha256_hex
from audit.v06.confirm.pipeline import N_FOLDS
from audit.v06.confirm.results import atom_text
from audit.v06.confirm.verdict import INVALID
from tesaron.enums import ComputationalStatus, EpistemicStatus

__all__ = ["DIR", "FORMAT", "build_inputs", "split_permutation"]

DIR = "F3_INPUTS"
FORMAT = "tesaron-v0.6-prr-inputs-1"


class InputsRefused(ValueError):
    """The inputs cannot be written from this result (an invalid run, a missing truth map, a split array that does not give the recorded assignment)."""


def split_permutation(vocab, seed: int, n_folds: int = N_FOLDS) -> tuple:
    """(the raw permutation as a list of ints, {atom: fold}): the array `folds.split_relation_atoms_balanced` draws for `vocab` and `seed`, drawn again
    with the same call on the same input from a generator of its own, and the assignment it gives under the rule of PLAN D3."""
    atoms = sorted(a for a in vocab if kind_of(a) != KIND_CLS)
    perm = np.random.Generator(np.random.PCG64(seed)).permutation(len(atoms))
    values = [int(v) for v in perm]
    return values, {atoms[v]: j % n_folds for j, v in enumerate(values)}


def _literal(lit) -> dict:
    return {"pred": lit.pred, "args": list(lit.args), "channel": lit.channel.name}


def _unit_status(unit) -> str:
    if unit.status is EpistemicStatus.OBSERVED:
        return "OBSERVED"
    if unit.status is ComputationalStatus.NOT_COMPUTED:
        return "NOT_COMPUTED"
    raise InputsRefused(f"a class unit has the status {unit.status!r}, which the input format does not hold")


def _double(x) -> str:
    x = float(x)
    if x != x or x in (float("inf"), float("-inf")):
        raise InputsRefused("a degree of a class unit is finite")
    return repr(x)


def _attempt_file(a, seeds) -> dict:
    if a.status == "generation_failed":
        return {"attempt": a.attempt, "stage_status": "generation_failed", "validity_reason": None}
    if a.status == "invalid":
        return {"attempt": a.attempt, "stage_status": "invalid", "validity_reason": a.reason}
    if a.status not in ("eligible", "ineligible"):
        raise InputsRefused(f"attempt {a.attempt} has the status {a.status!r}, which a successful run does not hold")
    record = a.record
    inputs = record.inputs
    vocab = set(inputs.vocab)
    if a.truth_map is None or set(a.truth_map) != vocab:
        raise InputsRefused(f"attempt {a.attempt}: the truth map is missing or does not hold exactly the vocabulary atoms")
    if seeds.split(a.attempt) != record.split_seed:
        raise InputsRefused(f"attempt {a.attempt}: the split seed of the record is not the seed table's")
    values, assignment = split_permutation(vocab, record.split_seed, N_FOLDS)
    if assignment != record.assignment:
        raise InputsRefused(f"attempt {a.attempt}: the redrawn split permutation does not give the recorded assignment")
    return {
        "attempt": a.attempt, "stage_status": "valid", "validity_reason": None,
        "sources": list(inputs.sources),
        "vocabulary": [atom_text(atom) for atom in sorted(vocab)],
        "rules": [{"id": r.id, "head": _literal(r.head), "body": [_literal(lit) for lit in r.body]} for r in inputs.rules],
        "reports": [{"row_id": str(r.row_id), "source": r.source, "atom": atom_text(r.atom), "polarity": r.polarity.name}
                    for r in sorted(inputs.reports, key=lambda r: r.row_id)],
        "class_units": [{"atom": atom_text(atom), "status": _unit_status(inputs.class_units[atom]),
                         "mu_pos": _double(inputs.class_units[atom].mu_pos.value), "mu_neg": _double(inputs.class_units[atom].mu_neg.value)}
                        for atom in sorted(inputs.class_units)],
        "truth": {atom_text(atom): bool(a.truth_map[atom]) for atom in sorted(vocab)},
        "split_permutation": {"provenance": {"role": "split", "attempt": a.attempt, "seed": str(record.split_seed)}, "values": values},
    }


def build_inputs(result, seeds, crit: float, f6_ok: bool) -> dict:
    """{path: bytes} of `F3_INPUTS/` for a successful run (outcomes 2, 3 and 4). `seeds`: the run's `SeedTable`; `crit`: the critical value used;
    `f6_ok`: the in-run F6 result. Refuses an invalid run: outcome 1 writes no inputs."""
    if result.outcome == INVALID or result.failure is not None or result.attempts is None:
        raise InputsRefused("an invalid run has no inputs for the post-run recomputation")
    ar = result.attempts
    files = {}
    for k, a in enumerate(ar.attempts):
        if a.attempt != k:
            raise InputsRefused("the attempts are not contiguous from 0")
        files[f"attempt_{k:02d}.json"] = canonical_bytes(_attempt_file(a, seeds))
    full = ar.n_eligible == ar.n_required
    if (result.bootstrap_index is not None) != full:
        raise InputsRefused("the bootstrap array exists iff n_required worlds were selected")
    if full:
        index = result.bootstrap_index
        if tuple(index.shape) != (BOOT.B, ar.n_required):
            raise InputsRefused("the bootstrap array does not have the shape (10000, N)")
        files["BOOTSTRAP.json"] = canonical_bytes({
            "provenance": {"role": "bootstrap", "index": 0, "seed": str(seeds.bootstrap)}, "n_rows": BOOT.B, "n_cols": ar.n_required,
            "rows": [[int(v) for v in row] for row in index]})
    files["RUN.json"] = canonical_bytes({
        "n_required": ar.n_required, "max_attempts": ar.max_attempts, "n_folds": N_FOLDS, "alpha_e": repr(EST.ALPHA_E), "t_crit": float.hex(float(crit)),
        "bootstrap_replicates": BOOT.B, "f6_ok": bool(f6_ok)})
    files["MANIFEST.json"] = canonical_bytes({"format": FORMAT, "files": {name: sha256_hex(files[name]) for name in sorted(files)}})
    return {f"{DIR}/{name}": data for name, data in sorted(files.items())}
