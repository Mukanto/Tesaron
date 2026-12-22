"""The frozen-dependency exception register of the v0.6 validation path (author decision on P1, option (b)).

The validation path is the static import closure of `audit/v06/confirm/` and `audit/v06/indep/` and, from part 3b, of the gate's two roots
`audit/v06/gate/h1_study.py` and `audit/v06/gate/certify.py` (PREREG 6.3, question 4). Inside it the world is read
through `.params` attribute accesses and one function, `support_degrees_from_world`, only at the places listed here. Every other
file of the closure outside `audit/v06/` is a frozen v0.5 file (its SHA-256 is pinned in `prereg/v05/FREEZE_v0.5.json`), so a
listed access cannot change without the pinned hash changing. `tests/test_v06_confirm_boundary.py` compares the closure, the
accesses and the references found in the code with this register; a new, a removed or a changed one fails there (a review gate:
a later phase that changes the closure updates this file deliberately).

Categories (exactly these labels):
  "structural"        reads the number of classes / relations / sources of the world (no truth).
  "encoder-context"   the frozen encoder's `Context.from_world`: the alias `p = world.params` (feature_sigma, prototypes(),
                      n_classes) and the call of `support_degrees_from_world`. The support goes into the context only; the
                      v0.6 path takes the class units of the shared encoding and rebuilds the relation units from each arm's
                      support (`audit/v06/units.py`).
  "legacy-evaluator"  v0.3 evaluator code that is in the closure but must never be called in a v0.6 run.

A `SupportReference.category` of None is not an exception category: it marks exactly two references that are not exceptions, the
sealed reader (`audit/v06/confirm/seal.py`, the one confirmatory import and call of `support_degrees_from_world`, permitted by
PREREG section 8.10) and the definition (`tesaron/degrees.py`). The boundary test pins that None occurs for these two files and
nowhere else, so a None can never hide an omission.

Plain data: no logic beyond constants. `accessed` lists one field per AST node (None: the node is not the receiver of an
attribute access, as the alias `p = world.params`; `alias_fields` then names what is read through the alias). `lines` are the
line numbers of the nodes; they are only checked for pinned files. `sha256` is None for a file that is not in the v0.5 freeze.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["CATEGORIES", "CLOSURE_FILES", "FREEZE_MANIFEST", "GATE_CLOSURE_FILES", "LEGACY_CALL_BANNED", "PARAMS_ACCESSES", "ParamsAccess",
           "SUPPORT_REFERENCES", "SupportReference"]

FREEZE_MANIFEST = "prereg/v05/FREEZE_v0.5.json"  # the keys are paths relative to prereg/v05
CATEGORIES = ("structural", "encoder-context", "legacy-evaluator")


@dataclass(frozen=True)
class ParamsAccess:
    module: str
    path: str  # relative to the repository root, forward slashes
    qualname: str  # enclosing function or class qualname
    expression: str  # the unparsed `.params` node
    accessed: tuple  # one field name per AST node (None: not the receiver of an attribute access)
    alias_fields: tuple  # fields read through an alias of the node
    category: str
    permitted: bool  # True: the one access the prereg allows (audit/v06/outer.py, world.params.n_sources)
    lines: tuple  # line number of each node
    node_count: int
    sha256: str | None  # the pinned SHA-256 of the file (FREEZE_v0.5.json), None if it is not a v0.5 file


@dataclass(frozen=True)
class SupportReference:
    module: str
    path: str
    qualname: str
    kind: str  # "import" | "use" | "definition"
    category: str | None  # None only for the sealed reader (seal.py) and the definition (degrees.py), which are not exceptions
    line: int
    sha256: str | None


PARAMS_ACCESSES = (
    ParamsAccess(
        'audit.checks', 'audit/checks.py', 'collect_g1', 'world.params',
        ('n_classes',), (), 'structural', False, (78,), 1,
        '003288fd2ca613198b93373f10f75a7c87ffead62bd0af34ef491e33b6918969'),
    ParamsAccess(
        'audit.fidelity', 'audit/fidelity.py', 'f4_details', 'world.params',
        ('n_classes',), (), 'structural', False, (144,), 1,
        '593e7aea8f5311b8c430a90713b5d083342322c8798b1d74941e1411cd9ed573'),
    ParamsAccess(
        'audit.run_v02', 'audit/run_v02.py', 'blind_input', 'world.params',
        ('n_classes', 'n_relations'), (), 'structural', False, (323, 324), 2,
        '0ff2722022de13697e2df7f0b65ef5c8903e82e464e7f24c984ca1b99d715316'),
    ParamsAccess(
        'tesaron.worlds.generator', 'tesaron/worlds/generator.py', 'World.vocabulary', 'self.params',
        ('n_classes', 'n_relations'), (), 'structural', False, (111, 111), 2,
        '0a0e383de16e709ba87b00ba6067f2b3365f168bcb3be124a6a94acbef018612'),
    ParamsAccess(
        'audit.v06.outer', 'audit/v06/outer.py', 'inputs_of', 'world.params',
        ('n_sources',), (), 'structural', True, (34,), 1,
        None),
    ParamsAccess(
        'tesaron.encoder.context', 'tesaron/encoder/context.py', 'Context.from_world', 'world.params',
        (None,), ('feature_sigma', 'prototypes', 'n_classes'), 'encoder-context', False, (51,), 1,
        'bc61d2efcf9ef60d27d3bcf65652853e600c1f3cc55a3e661b295425f3d236ad'),
    ParamsAccess(
        'audit.v03.per_world', 'audit/v03/per_world.py', 'evaluate_world_v03', 'world.params',
        ('source_reliabilities',), (), 'legacy-evaluator', False, (130,), 1,
        'b2870705bd122aee4102160a05472e991824b989e1c74636db8a8928a3fe2b43'),
    ParamsAccess(
        'audit.v03.run_v03', 'audit/v03/run_v03.py', 'blind_input', 'world.params',
        ('n_classes', 'n_relations', 'source_reliabilities'), (), 'legacy-evaluator', False, (370, 370, 374), 3,
        '572cc77cb7f2859b312be71d7fb97936dd5d641226d1fd4d0832b3e60136027a'),
)

SUPPORT_REFERENCES = (
    SupportReference('audit.v06.confirm.seal', 'audit/v06/confirm/seal.py', '<module>', 'import', None, 21, None),
    SupportReference('audit.v06.confirm.seal', 'audit/v06/confirm/seal.py', '_true_support', 'use', None, 40, None),
    SupportReference('tesaron.degrees', 'tesaron/degrees.py', 'support_degrees_from_world', 'definition', None, 130, 'a7463f4437761130914635d8d1924d462daf71453f43dcbbe05cb6194f7aca8d'),
    SupportReference('tesaron.encoder.context', 'tesaron/encoder/context.py', '<module>', 'import', 'encoder-context', 9, 'bc61d2efcf9ef60d27d3bcf65652853e600c1f3cc55a3e661b295425f3d236ad'),
    SupportReference('tesaron.encoder.context', 'tesaron/encoder/context.py', 'Context.from_world', 'use', 'encoder-context', 62, 'bc61d2efcf9ef60d27d3bcf65652853e600c1f3cc55a3e661b295425f3d236ad'),
)

# Never called in a v0.6 run (the dynamic test monitors these two code objects).
LEGACY_CALL_BANNED = (("audit.v03.per_world", "evaluate_world_v03"), ("audit.v03.run_v03", "blind_input"))

# The closure inventory: every module file of the static import closure, sorted (154 files: the 148 of part 3a, which were the 126 modules found before this
# register existed, this register itself (a module of confirm/ is a start of the closure), the phase-2a modules confirm/h2.py,
# confirm/h3.py, confirm/h3_fixture.py and indep/h3.py, and the phase-2b modules confirm/contested.py, descriptive.py, further.py,
# masks.py, sensitivity.py, sensitivity_arms.py, structure.py and t2.py plus the three frozen v0.5 files that confirm/t2.py reaches,
# audit/v05/t2.py, audit/v05/runner/__init__.py and audit/v05/runner/arms.py, and audit/v05/runner/variants.py, which confirm/t2.py
# reaches for T-2-S's frozen permutation function (all four in FREEZE_v0.5.json with equal hashes), and the phase-3a modules confirm/run_v06.py,
# runlog.py, package.py and dev_v06.py with audit/v06/allowlist.py (the dev mode's output allowlist). None
# of them adds a `.params` access or a reference to `support_degrees_from_world`. Part 3b adds the five files of `audit/v06/gate/` (`__init__.py`,
# certify.py, common.py, h1_study.py, lock.py), reached from the two roots: the closure of the roots adds no other file, no `.params` access and no reference to
# `support_degrees_from_world`, and reaches none of seal, sealed_labels, sealed_eligibility, the runners (confirm/runner.py, audit/v05/runner/) or the plasmode
# (`tests/test_v06_gate_boundary.py`). The dry run `gate/dryrun.py` is a command outside the closure: nothing imports it. Part 3b also adds `confirm/worldpath.py`,
# the one implementation of the world path (`_generate`, `_encode`, `EncodingScopeError`) that `attempts.py` re-exports and the gate uses: 154 files in all. It
# imports only `audit/v05/worlds.py`, `audit/v06/drawing.py` and `tesaron.encoder`, all already in the closure, and adds no `.params` access and no reference to
# `support_degrees_from_world`. Part 3c-2 B adds `confirm/results.py` (the run's `RESULTS.json` object) and `confirm/f3_inputs.py` (the files of `F3_INPUTS/`): 156
# files in all. They import only modules already in the closure (`audit/v04/diagnosis.py`, `audit/v06/estimate.py`, `confirm/bootstrap.py`, `package.py`,
# `pipeline.py`, `verdict.py`, `h1.py`, `h2.py`, `mirror.py`, `primary.py`, `summary.py`, `values.py`, `contested.py`), no truth path (neither `seal`, nor `sealed_labels`,
# nor `access`, nor `runner`), and add no `.params` access and no reference to `support_degrees_from_world`. `audit/v06/f3/compare.py` and `check_inputs.py` are
# commands outside the closure: nothing imports them and they import nothing of the repository.
CLOSURE_FILES = (
    'audit/__init__.py',
    'audit/aggregate.py',
    'audit/cache.py',
    'audit/checks.py',
    'audit/descriptive.py',
    'audit/design/__init__.py',
    'audit/design/draw_study.py',
    'audit/design/v03_tau_rule_study.py',
    'audit/exact.py',
    'audit/fidelity.py',
    'audit/freeze.py',
    'audit/hashing.py',
    'audit/indep/__init__.py',
    'audit/indep/abduction.py',
    'audit/indep/h_closure.py',
    'audit/indep/pcm_loop.py',
    'audit/indep/units.py',
    'audit/oracle.py',
    'audit/per_world.py',
    'audit/prefreeze_check.py',
    'audit/run_v02.py',
    'audit/seeds.py',
    'audit/subproc.py',
    'audit/system.py',
    'audit/tau.py',
    'audit/twins/__init__.py',
    'audit/twins/_decode_variant.py',
    'audit/twins/_source.py',
    'audit/twins/n1.py',
    'audit/twins/n2.py',
    'audit/twins/n3.py',
    'audit/twins/n4.py',
    'audit/twins/n5.py',
    'audit/twins/n6.py',
    'audit/twins/n7.py',
    'audit/twins/n8.py',
    'audit/twins/nt.py',
    'audit/v03/__init__.py',
    'audit/v03/aggregate.py',
    'audit/v03/checks.py',
    'audit/v03/controls.py',
    'audit/v03/per_world.py',
    'audit/v03/redact.py',
    'audit/v03/run_v03.py',
    'audit/v03/seeds.py',
    'audit/v03/subproc.py',
    'audit/v03/tau.py',
    'audit/v03/worlds.py',
    'audit/v03/worldset.py',
    'audit/v04/__init__.py',
    'audit/v04/diagnosis.py',
    'audit/v04/prestudy.py',
    'audit/v05/__init__.py',
    'audit/v05/estimator.py',
    'audit/v05/runner/__init__.py',
    'audit/v05/runner/arms.py',
    'audit/v05/runner/variants.py',
    'audit/v05/statements.py',
    'audit/v05/t2.py',
    'audit/v05/worlds.py',
    'audit/v06/__init__.py',
    'audit/v06/allowlist.py',
    'audit/v06/auc.py',
    'audit/v06/confirm/__init__.py',
    'audit/v06/confirm/access.py',
    'audit/v06/confirm/arms.py',
    'audit/v06/confirm/attempts.py',
    'audit/v06/confirm/bootstrap.py',
    'audit/v06/confirm/chain.py',
    'audit/v06/confirm/contested.py',
    'audit/v06/confirm/descriptive.py',
    'audit/v06/confirm/dev_v06.py',
    'audit/v06/confirm/eligibility.py',
    'audit/v06/confirm/f3_inputs.py',
    'audit/v06/confirm/failure.py',
    'audit/v06/confirm/fidelity.py',
    'audit/v06/confirm/frozen_register.py',
    'audit/v06/confirm/further.py',
    'audit/v06/confirm/h1.py',
    'audit/v06/confirm/h2.py',
    'audit/v06/confirm/h3.py',
    'audit/v06/confirm/h3_fixture.py',
    'audit/v06/confirm/masks.py',
    'audit/v06/confirm/mirror.py',
    'audit/v06/confirm/package.py',
    'audit/v06/confirm/pipeline.py',
    'audit/v06/confirm/primary.py',
    'audit/v06/confirm/report.py',
    'audit/v06/confirm/results.py',
    'audit/v06/confirm/run_v06.py',
    'audit/v06/confirm/runlog.py',
    'audit/v06/confirm/runner.py',
    'audit/v06/confirm/salt.py',
    'audit/v06/confirm/seal.py',
    'audit/v06/confirm/seeds.py',
    'audit/v06/confirm/sensitivity.py',
    'audit/v06/confirm/sensitivity_arms.py',
    'audit/v06/confirm/structure.py',
    'audit/v06/confirm/summary.py',
    'audit/v06/confirm/t2.py',
    'audit/v06/confirm/values.py',
    'audit/v06/confirm/verdict.py',
    'audit/v06/confirm/worldpath.py',
    'audit/v06/drawing.py',
    'audit/v06/estimate.py',
    'audit/v06/folds.py',
    'audit/v06/gate/__init__.py',
    'audit/v06/gate/certify.py',
    'audit/v06/gate/common.py',
    'audit/v06/gate/h1_study.py',
    'audit/v06/gate/lock.py',
    'audit/v06/groups.py',
    'audit/v06/indep/__init__.py',
    'audit/v06/indep/auc.py',
    'audit/v06/indep/closure.py',
    'audit/v06/indep/folds.py',
    'audit/v06/indep/groups.py',
    'audit/v06/indep/h3.py',
    'audit/v06/indep/mirror.py',
    'audit/v06/indep/s12.py',
    'audit/v06/indep/scores.py',
    'audit/v06/indep/selection.py',
    'audit/v06/indep/universe.py',
    'audit/v06/outer.py',
    'audit/v06/pairs.py',
    'audit/v06/scores.py',
    'audit/v06/sealed_labels.py',
    'audit/v06/seeds.py',
    'audit/v06/ttest.py',
    'audit/v06/units.py',
    'audit/v06/universe.py',
    'audit/worldset.py',
    'tesaron/__init__.py',
    'tesaron/atoms.py',
    'tesaron/belnap/__init__.py',
    'tesaron/belnap/interface.py',
    'tesaron/criterion/__init__.py',
    'tesaron/criterion/baselines.py',
    'tesaron/criterion/metrics.py',
    'tesaron/criterion/wisdom.py',
    'tesaron/decoder/__init__.py',
    'tesaron/decoder/abduction.py',
    'tesaron/decoder/connectives.py',
    'tesaron/decoder/datalog.py',
    'tesaron/decoder/decode.py',
    'tesaron/degrees.py',
    'tesaron/encoder/__init__.py',
    'tesaron/encoder/context.py',
    'tesaron/encoder/core.py',
    'tesaron/encoder/pcm.py',
    'tesaron/enums.py',
    'tesaron/meaning/__init__.py',
    'tesaron/meaning/unit.py',
    'tesaron/serialize.py',
    'tesaron/worlds/__init__.py',
    'tesaron/worlds/generator.py',
)

# The gate's own closure (part 3b): the module files of the static import closure of its two roots, `audit/v06/gate/h1_study.py` and `audit/v06/gate/certify.py`,
# sorted. An inventory, not a threshold: the closure of the roots must equal it exactly, and every file in it is in CLOSURE_FILES. A new import of the gate, even of a
# module that is in the closure already, changes this tuple on purpose (`tests/test_v06_gate_boundary.py`).
GATE_CLOSURE_FILES = (
    'audit/__init__.py',
    'audit/aggregate.py',
    'audit/cache.py',
    'audit/checks.py',
    'audit/descriptive.py',
    'audit/design/__init__.py',
    'audit/design/draw_study.py',
    'audit/design/v03_tau_rule_study.py',
    'audit/exact.py',
    'audit/fidelity.py',
    'audit/freeze.py',
    'audit/hashing.py',
    'audit/indep/__init__.py',
    'audit/indep/abduction.py',
    'audit/indep/h_closure.py',
    'audit/indep/pcm_loop.py',
    'audit/indep/units.py',
    'audit/oracle.py',
    'audit/per_world.py',
    'audit/prefreeze_check.py',
    'audit/run_v02.py',
    'audit/seeds.py',
    'audit/subproc.py',
    'audit/system.py',
    'audit/tau.py',
    'audit/twins/__init__.py',
    'audit/twins/_decode_variant.py',
    'audit/twins/_source.py',
    'audit/twins/n1.py',
    'audit/twins/n2.py',
    'audit/twins/n3.py',
    'audit/twins/n4.py',
    'audit/twins/n5.py',
    'audit/twins/n6.py',
    'audit/twins/n7.py',
    'audit/twins/n8.py',
    'audit/twins/nt.py',
    'audit/v03/__init__.py',
    'audit/v03/aggregate.py',
    'audit/v03/checks.py',
    'audit/v03/controls.py',
    'audit/v03/per_world.py',
    'audit/v03/redact.py',
    'audit/v03/run_v03.py',
    'audit/v03/seeds.py',
    'audit/v03/subproc.py',
    'audit/v03/tau.py',
    'audit/v03/worlds.py',
    'audit/v03/worldset.py',
    'audit/v04/__init__.py',
    'audit/v04/diagnosis.py',
    'audit/v04/prestudy.py',
    'audit/v05/__init__.py',
    'audit/v05/estimator.py',
    'audit/v05/statements.py',
    'audit/v05/worlds.py',
    'audit/v06/__init__.py',
    'audit/v06/auc.py',
    'audit/v06/confirm/__init__.py',
    'audit/v06/confirm/access.py',
    'audit/v06/confirm/arms.py',
    'audit/v06/confirm/chain.py',
    'audit/v06/confirm/h1.py',
    'audit/v06/confirm/pipeline.py',
    'audit/v06/confirm/salt.py',
    'audit/v06/confirm/values.py',
    'audit/v06/confirm/worldpath.py',
    'audit/v06/drawing.py',
    'audit/v06/estimate.py',
    'audit/v06/folds.py',
    'audit/v06/gate/__init__.py',
    'audit/v06/gate/certify.py',
    'audit/v06/gate/common.py',
    'audit/v06/gate/h1_study.py',
    'audit/v06/gate/lock.py',
    'audit/v06/groups.py',
    'audit/v06/outer.py',
    'audit/v06/scores.py',
    'audit/v06/seeds.py',
    'audit/v06/ttest.py',
    'audit/v06/units.py',
    'audit/v06/universe.py',
    'audit/worldset.py',
    'tesaron/__init__.py',
    'tesaron/atoms.py',
    'tesaron/belnap/__init__.py',
    'tesaron/belnap/interface.py',
    'tesaron/criterion/__init__.py',
    'tesaron/criterion/baselines.py',
    'tesaron/criterion/metrics.py',
    'tesaron/criterion/wisdom.py',
    'tesaron/decoder/__init__.py',
    'tesaron/decoder/abduction.py',
    'tesaron/decoder/connectives.py',
    'tesaron/decoder/datalog.py',
    'tesaron/decoder/decode.py',
    'tesaron/degrees.py',
    'tesaron/encoder/__init__.py',
    'tesaron/encoder/context.py',
    'tesaron/encoder/core.py',
    'tesaron/encoder/pcm.py',
    'tesaron/enums.py',
    'tesaron/meaning/__init__.py',
    'tesaron/meaning/unit.py',
    'tesaron/serialize.py',
    'tesaron/worlds/__init__.py',
    'tesaron/worlds/generator.py',
)
