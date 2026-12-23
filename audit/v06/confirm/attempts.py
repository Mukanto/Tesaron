"""A9 (PREREG_v0.6 section 3.1, 8 step 11): the attempt loop and the selection of the first N eligible worlds.

Order within the run, exactly as written:
  1. for each attempt i = 0, 1, ...: generate the world (`generate_world_v05(world seed, 4)`) and apply v0.3's validity check; a
     generation failure or a validity rejection counts against the maximum number of attempts (64) and is never replaced;
  2. in every valid world, without the correctness labels: the fold split, the S-12 estimates, the scores, the universe and the
     groups of every arm, then F1 to F4 on this world, whether or not it turns out eligible;
  3. only then the reference labels of this world are read and the eligibility (D2.4) is evaluated; an ineligible world counts
     against the maximum too. Right after the labels of the four folds and before the eligibility, the complete dictionary-wide truth map
     is read through the SAME reader (B-K1, the author's text of section 8 step 11.3): the label of the POS claim of every vocabulary
     atom, in the claim form of the universe, kept in `AttemptRecord.truth_map` as {atom: bool} (exactly the vocabulary atoms; anything
     else is a programming error). It is an input of the post-run recomputation (`confirm.f3_inputs`) and no analysis of the run uses it;
     a world that ends the run before its labels reads no map;
  4. the first N eligible worlds in attempt order are selected; generation stops after the N-th eligible world or after the last
     attempt; F8 then checks the eligibility and the selection.
For an eligible world the T-2 statement sets (in-sample, the 20 shuffled, the four cross-fitted; a truth-free hook, `Hooks.t2_statements`) and the
labels of their claims, in one read, come after the labels of its folds (`confirm.t2`; secondary, descriptive); an ineligible world reads none. A failed fidelity control, a broken universe invariant (`SCORE_INVARIANT`), a disagreement of the two score computations (`SCORE_DISAGREEMENT`)
or a refused encoding scope ends the loop at once (fail-fast, U6) with the
first failure (code, stage, attempt, fold): no later control runs and no further label is read. The truth enters only through the injected `TruthAccess`; without one nothing is generated.

`Hooks` holds the world construction and the truth-free steps (production by default) so that tests can drive the loop with
hand-built sequences. `truth_map_claims` (production: the POS claim of every vocabulary atom) names the claims of the truth map; like
`t2_statements` it is None in a hand-built `Hooks`, which then reads no map (a record without a map has no post-run recomputation inputs).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from audit.hashing import encoding_hash
from audit.v05.worlds import check_valid_v05
from audit.v06.confirm import arms as ARMS
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import t2 as T2
from audit.v06.confirm.access import require_access
from audit.v06.confirm.eligibility import world_eligible
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.pipeline import ScoreDisagreement, build_world_record
from audit.v06.confirm.worldpath import EncodingScopeError, _encode, _generate  # the one implementation of the world path (worldpath.py); old names kept
from audit.v06.outer import inputs_of
from audit.v06.universe import InvariantViolation
from tesaron.enums import Channel
from tesaron.serialize import canonical_hash
from tesaron.worlds import WorldGenerationError

__all__ = ["AttemptRecord", "AttemptsResult", "EncodingScopeError", "Hooks", "N_REQUIRED", "STATUSES", "pos_claims_of", "production_hooks",
           "run_attempts"]

N_REQUIRED = 30
MAX_ATTEMPTS = 64
STATUSES = ("generation_failed", "invalid", "ineligible", "eligible", "run_invalid")


@dataclass(frozen=True)
class Hooks:
    generate: Callable = _generate  # seed -> world; may raise WorldGenerationError
    encode: Callable = _encode  # (world, encoder seed) -> (context, encoding)
    validate: Callable = check_valid_v05  # (world, context, encoding) -> (valid, reason, |H|)
    inputs_of: Callable = inputs_of  # (world, context, encoding) -> WorldInputs
    build_record: Callable = build_world_record  # (inputs, split seed, true support) -> WorldRecord
    fidelity: Callable = FID.run_f1_f4  # record -> [FidelityResult]
    t2_statements: Callable | None = None  # (inputs, record, raw attempt index, seeds) -> T2.WorldStatements (truth-free); None: no T-2
    world_hash: Callable | None = None  # world -> canonical SHA-256 (A60); None: no hash recorded
    encoding_hash: Callable | None = None  # encoding -> canonical SHA-256 (A60); None: no hash recorded
    truth_map_claims: Callable | None = None  # inputs -> {atom: claim} of the truth map (B-K1); None: no truth map is read


def pos_claims_of(inputs) -> dict:
    """{atom: (Channel.POS, atom)} for every vocabulary atom of `inputs`: the claims of the truth map, in the claim form of the universe."""
    return {atom: (Channel.POS, atom) for atom in sorted(inputs.vocab)}


def production_hooks() -> Hooks:
    return Hooks(t2_statements=T2.world_statements, world_hash=canonical_hash, encoding_hash=encoding_hash, truth_map_claims=pos_claims_of)


def _read_truth_map(labeler, inputs, claims_of: Callable) -> dict:
    """B-K1: {atom: correct?} of the POS claim of every vocabulary atom, read through `labeler` (the reader of the fold labels). Exactly the
    vocabulary atoms are the keys; a claim set or an answer that does not cover them is a programming error (ValueError)."""
    claims = dict(claims_of(inputs))
    if set(claims) != set(inputs.vocab):
        raise ValueError("the truth map must cover exactly the vocabulary atoms")
    if any(claim != (Channel.POS, atom) for atom, claim in claims.items()):
        raise ValueError("the truth map reads the POS claim of each atom")
    answers = labeler.claim_labels([claims[a] for a in sorted(claims)])
    if set(answers) != set(claims.values()):
        raise ValueError("the truth map read does not answer exactly the claims asked")
    return {atom: bool(answers[claims[atom]]) for atom in sorted(claims)}


@dataclass(frozen=True)
class AttemptRecord:
    attempt: int
    status: str  # one of STATUSES
    reason: str = ""  # the validity reason of an invalid world
    record: object = None  # the WorldRecord of a valid world
    labels: tuple | None = None  # per evaluation fold {claim: correct?}, read after F1 to F4
    truth_map: dict | None = None  # B-K1: {vocabulary atom: label of its POS claim}, read right after the fold labels; no analysis uses it
    failures: tuple = ()  # [(fold, component)] of an ineligible world
    fidelity: tuple = ()
    t2: object = None  # the WorldT2 of an eligible world (T-2 secondary analysis; its claims' labels were read after the folds')
    world_hash: str = ""  # A60: the canonical SHA-256 of the generated world ("" if not generated or not hashed)
    encoding_hash: str = ""  # A60: the canonical SHA-256 of its encoding ("" if not encoded or not hashed)


@dataclass(frozen=True)
class AttemptsResult:
    attempts: tuple
    selected: tuple  # attempt indices of the selected eligible worlds, in attempt order
    invalid: tuple  # (code, stage) of the failed invariant (fail-fast: at most one); non-empty = an invalid run
    n_required: int
    max_attempts: int
    fidelity: tuple = ()  # the F8 result, if it ran
    failure: Failure | None = None  # the first failure with its attempt index and fold

    @property
    def n_attempts(self) -> int:
        return len(self.attempts)

    @property
    def n_eligible(self) -> int:
        return len(self.selected)

    def counts(self) -> dict:
        return {s: sum(1 for a in self.attempts if a.status == s) for s in STATUSES}

    @property
    def selected_attempts(self) -> tuple:
        return tuple(self.attempts[i] for i in self.selected)


def run_attempts(seeds, access, *, n_required: int = N_REQUIRED, max_attempts: int = MAX_ATTEMPTS, hooks: Hooks | None = None,
                 log: Callable | None = None, progress: Callable | None = None) -> AttemptsResult:
    """Run the attempts of PREREG section 8 step 11. `seeds`: an object with world(i), encoding(i) and split(i) (a `SeedTable`).
    `access`: the injected `TruthAccess`; TruthRefused before anything is generated if it is not one. `progress(attempt, status,
    world_hash, encoding_hash)`, if given, is called after every attempt with its structural outcome only (the run log's counters)."""
    access = require_access(access)
    hooks = hooks or production_hooks()
    attempts: list = []
    selected: list = []
    invalid: list = []
    run_failures: list = []

    def add(rec: AttemptRecord):
        attempts.append(rec)
        if progress is not None:
            progress(rec.attempt, rec.status, rec.world_hash, rec.encoding_hash)

    def stop(code: str, i: int, record=None, fidelity=(), fold=None, hashes=("", "")):
        run_failures.append(Failure(code, f"attempt {i}", i, fold))
        invalid.append(run_failures[0].as_pair())
        add(AttemptRecord(i, "run_invalid", record=record, fidelity=tuple(fidelity), world_hash=hashes[0], encoding_hash=hashes[1]))

    for i in range(max_attempts):
        if len(selected) == n_required:
            break
        try:
            world = hooks.generate(seeds.world(i))
        except WorldGenerationError:
            add(AttemptRecord(i, "generation_failed"))
            continue
        w_hash = hooks.world_hash(world) if hooks.world_hash is not None else ""
        try:
            ctx, enc = hooks.encode(world, seeds.encoding(i))
        except EncodingScopeError:
            stop("ENCODING_SCOPE", i, hashes=(w_hash, ""))
            break
        e_hash = hooks.encoding_hash(enc) if hooks.encoding_hash is not None else ""
        valid, reason, _ = hooks.validate(world, ctx, enc)  # |H| is dropped at once
        if not valid:
            add(AttemptRecord(i, "invalid", reason=reason, world_hash=w_hash, encoding_hash=e_hash))
            continue
        inputs = hooks.inputs_of(world, ctx, enc)
        true_support = ARMS.true_support_of(access, world, inputs.sources)
        try:
            record = hooks.build_record(inputs, seeds.split(i), true_support)
        except InvariantViolation as exc:
            stop("SCORE_INVARIANT", i, fold=getattr(exc, "fold", None), hashes=(w_hash, e_hash))
            break
        except ScoreDisagreement as exc:
            stop("SCORE_DISAGREEMENT", i, fold=exc.fold, hashes=(w_hash, e_hash))
            break
        results = tuple(hooks.fidelity(record))  # F1 to F4, before any label of this world is read
        failed = [r for r in results if not r.ok]
        if failed:
            stop(failed[0].code, i, record, results, failed[0].fold, (w_hash, e_hash))
            break
        labeler = access.labels(world)
        labels = tuple(labeler.claim_labels(list(fr.universe)) for fr in record.folds)
        truth_map = _read_truth_map(labeler, inputs, hooks.truth_map_claims) if hooks.truth_map_claims is not None else None  # B-K1: after the fold labels, before eligibility
        ok, failures = world_eligible([fr.groups for fr in record.folds], labels)
        t2 = None
        if ok and hooks.t2_statements is not None:  # the labels of the in-sample statements' claims, read after the folds' labels
            statements = hooks.t2_statements(inputs, record, i, seeds)  # i is the RAW attempt index (the perm seeds are 20 i + p)
            t2 = T2.world_t2(statements, labeler.claim_labels(T2.claims_of_world(statements)))
        add(AttemptRecord(i, "eligible" if ok else "ineligible", record=record, labels=labels, truth_map=truth_map, failures=tuple(failures),
                          fidelity=results, t2=t2, world_hash=w_hash, encoding_hash=e_hash))
        if ok:
            selected.append(i)
        if log is not None:
            log(i + 1, len(selected))
    f8 = ()
    if not invalid:
        problems = FID.f8(attempts, selected, n_required, max_attempts)
        f8 = (FID.result("F8", problems),)
        if problems:
            run_failures.append(Failure("F8", "selection"))
            invalid.append(run_failures[0].as_pair())
    return AttemptsResult(tuple(attempts), tuple(selected), tuple(invalid), n_required, max_attempts, f8,
                          run_failures[0] if run_failures else None)
