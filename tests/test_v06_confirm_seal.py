"""A10, A10b, A15 (PREREG_v0.6 section 8.10, U3): the confirmatory truth module and its only importer. `seal.open_seal` runs the chain
check and the SALT pre-check itself and reads nothing if either fails (spies on the two real truth readers); the runner derives
the seeds, runs the attempts with the sealed access and turns every failure before the loop into an invalid run. The labels and
reliabilities here are synthetic: the two real readers are replaced by spies, so no world's truth is touched."""

import inspect
import json
import unittest
from types import SimpleNamespace
from unittest import mock

from audit.v06.confirm import attempts as AT
from audit.v06.confirm import chain as CH
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import runner as RUNNER
from audit.v06.confirm import salt as S
from audit.v06.confirm import seal as SEAL
from audit.v06.confirm import seeds as SEEDS
from audit.v06.confirm.access import TruthAccess
from audit.v06.ttest import t_crit_95
from tests.test_v06_confirm_common import build_fold, claim_key, hand_built_records
from tests.test_v06_confirm_salt import SALT_HEX, PrecheckCase
from tests.test_v06_confirm_chain import SKIP_GIT, put
from tesaron.worlds import WorldGenerationError


class Spies:
    """Replace the two real truth readers of seal.py by recording fakes."""

    def __init__(self):
        self.labeler_calls, self.support_calls = [], []
        self.labels_for = lambda claim: True

        outer = self

        class FakeLabels:
            def __init__(self, world):
                outer.labeler_calls.append(world)
                self.world = world

            def claim_labels(self, claims):
                return {c: outer.labels_for(c) for c in claims}

        self.cls = FakeLabels

    def support(self, world):
        self.support_calls.append(world)
        return {"s0": SimpleNamespace(value=0.7), "s1": SimpleNamespace(value=0.9)}

    def __enter__(self):
        self.patches = [mock.patch.object(SEAL, "SealedLabels", self.cls), mock.patch.object(SEAL, "support_degrees_from_world", self.support)]
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in self.patches:
            p.stop()

    @property
    def reads(self):
        return len(self.labeler_calls) + len(self.support_calls)


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class SealTests(PrecheckCase):
    def test_a_valid_chain_opens_the_seal_and_the_readers_are_the_real_ones_only_when_called(self):
        self.build()
        with Spies() as spies:
            sealed = SEAL.open_seal(self.root)
            self.assertEqual(spies.reads, 0)  # opening the seal reads nothing
            self.assertIsInstance(sealed.access, TruthAccess)
            self.assertEqual((sealed.token.core, sealed.token.salt), (self.core, SALT_HEX))
            self.assertEqual(sealed.precheck.digest, S.digest(SALT_HEX))
            world = object()
            labeler = sealed.access.labels(world)
            self.assertEqual(spies.labeler_calls, [world])
            self.assertEqual(labeler.claim_labels(["c"]), {"c": True})
            self.assertEqual(sealed.access.true_support(world), {"s0": 0.7, "s1": 0.9})
            self.assertEqual(spies.support_calls, [world])

    def test_it_accepts_no_validity_flag_from_its_caller(self):
        params = set(inspect.signature(SEAL.open_seal).parameters)
        self.assertEqual(params, {"repo", "entry", "mode"})  # a run mode, not a validity flag
        self.build()
        with Spies():
            with self.assertRaises(TypeError):
                SEAL.open_seal(self.root, chain_valid=True)

    def test_a_failed_chain_check_reads_nothing_and_builds_no_access(self):
        self.build(addendum=None)  # no addendum: the chain check's addendum reader fails
        for tamper in ("addendum", "manifest"):
            if tamper == "manifest":
                self.fresh_repo()  # an empty repository: no manifest at all
            with Spies() as spies:
                with self.assertRaises(CH.ChainFailure):
                    SEAL.open_seal(self.root)
                self.assertEqual(spies.reads, 0)

    def test_a_failed_salt_precheck_reads_nothing(self):
        for deviation in ({"salt_doc": {"method": "secrets.token_hex(32)"}}, {"salt_doc": {"drawn_by": "someone"}},
                          {"record_doc": {"drawn_utc": "2026-12-02T10:00:01Z"}}):
            self.build(**deviation)
            with Spies() as spies:
                with self.assertRaises(S.PrecheckFailure):
                    SEAL.open_seal(self.root)
                self.assertEqual(spies.reads, 0)

    def test_the_run_mode_reaches_the_chain_check(self):
        self.build()
        with Spies():
            with self.assertRaises(ValueError):
                SEAL.open_seal(self.root, mode="dev")
            with self.assertRaises(CH.ChainFailure) as cm:
                SEAL.open_seal(self.root, mode="reproduce")  # the salt commit is not on the public main yet
            self.assertEqual(cm.exception.code, "CHAIN_SALT_NOT_PUBLIC")
            self.push()
            self.assertEqual(SEAL.open_seal(self.root, mode="reproduce").token.salt_commit, self.salt_commit)
            with self.assertRaises(CH.ChainFailure) as cm:
                SEAL.open_seal(self.root, mode="test")  # published: mode test refuses
            self.assertEqual(cm.exception.code, "CHAIN_SALT_PUBLIC")

    def test_the_entry_file_must_be_in_the_manifest(self):
        self.build()
        with Spies() as spies:
            with self.assertRaises(CH.ChainFailure) as cm:
                SEAL.open_seal(self.root, entry=self.root / "audit" / "elsewhere.py")
            self.assertEqual(cm.exception.code, "CHAIN_ENTRY")
            self.assertEqual(spies.reads, 0)
            self.assertIsNotNone(SEAL.open_seal(self.root, entry=self.root / "audit" / "v06" / "confirm" / "run_v06.py"))

    def test_the_chain_check_runs_before_the_precheck_and_both_run_every_time(self):
        self.build()
        order = []
        real_check, real_pre = CH.check, S.precheck
        with Spies(), mock.patch.object(SEAL.chain, "check", lambda *a, **k: order.append("chain") or real_check(*a, **k)), \
                mock.patch.object(SEAL.salt, "precheck", lambda *a, **k: order.append("precheck") or real_pre(*a, **k)):
            SEAL.open_seal(self.root)
            SEAL.open_seal(self.root)
        self.assertEqual(order, ["chain", "precheck", "chain", "precheck"])


# ------------------------------------------------------------------------------------------------------------ the runner
class FakeWorlds:
    """Hooks that build two eligible worlds from hand-built folds, keyed by the derived seeds."""

    def __init__(self, table, labels_out):
        self.index = {table.world(i): i for i in range(64)}
        self.labels_out = labels_out
        self.calls = []
        self.hooks = AT.Hooks(generate=self.generate, encode=lambda world, seed: ("ctx", "enc"), validate=lambda w, c, e: (True, "", 0),
                              inputs_of=lambda w, c, e: SimpleNamespace(i=w.i, sources=("s0", "s1")), build_record=self.build,
                              fidelity=lambda record: [FID.FidelityResult(c, True) for c in ("F1", "F2", "F3", "F4")])

    def generate(self, seed):
        self.calls.append(("generate", seed))
        if self.index[seed] == 0:
            raise WorldGenerationError("planned")
        return SimpleNamespace(i=self.index[seed])

    def build(self, inputs, split_seed, true_support):
        from fractions import Fraction as Fr

        aucs = [(Fr(1), Fr(3, 4), Fr(3, 4))] * 4 if inputs.i % 2 else [(Fr(3, 4), Fr(3, 4), Fr(3, 4))] * 4
        folds = [build_fold(a, claim_key) for a in aucs]
        for scores, groups, labels in folds:
            self.labels_out.update(labels)
        return SimpleNamespace(attempt=inputs.i, folds=tuple(SimpleNamespace(scores={"L": f[0]}, groups=f[1], universe=tuple(f[0]))
                                                              for f in folds))


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class RunnerTests(PrecheckCase):
    def setUp(self):
        super().setUp()
        self.crit1 = t_crit_95(1)

    def run_fake(self, crit="library", **kw):
        self.build(**kw)
        core = json.loads((self.root / "prereg/v06/FREEZE_v0.6.json").read_text(encoding="utf-8"))["core_sha256"]
        table = SEEDS.SeedTable.from_salt(core, SALT_HEX)
        labels = {}
        worlds = FakeWorlds(table, labels)
        spies = Spies()
        spies.labels_for = lambda claim: labels[claim]
        with spies, hand_built_records():  # hand-built records: no H3 or H2
            out = RUNNER.confirmatory_run(self.root, entry=None, hooks=worlds.hooks, n_required=2, max_attempts=4,
                                        crit=self.crit1 if crit == "library" else crit)
        return out, spies, worlds

    def test_a_complete_run_through_the_seal(self):
        out, spies, worlds = self.run_fake()
        res = out.result
        # world values 5/6 and 3/4: mean 19/24, variance 1/288, t^2 = 2 (7/24)^2 * 288 = 49, t = 7 > 6.31 (one degree of freedom)
        self.assertEqual((res.outcome, res.h1.t), ("supported", 7.0))
        self.assertEqual((res.attempts.n_attempts, res.attempts.n_eligible), (3, 2))  # attempt 0 failed to generate
        self.assertEqual(len(spies.labeler_calls), 2)  # labels read for the two valid worlds only
        self.assertEqual((out.lines[1], out.lines[2].split(":")[0]), ("", "H1 is supported"))  # 2026-12-23: after the first line
        self.assertEqual(res.attempts.attempts[0].status, "generation_failed")

    def test_a_failed_chain_is_an_invalid_run_with_every_counter_not_yet_evaluated_and_the_seal_reads_nothing(self):
        out, spies, worlds = self.run_fake(addendum=None)
        self.assertEqual(spies.reads, 0)
        self.assertEqual(worlds.calls, [])  # not a single attempt
        self.assertEqual(out.result.outcome, "invalid")
        self.assertEqual((out.result.failure.code, out.result.failure.stage), ("CHAIN_ADDENDUM_COMMIT", "chain"))
        self.assertIn("Attempts made: not yet evaluated.", out.lines)
        self.assertIn("Eligible worlds: not yet evaluated.", out.lines)
        self.assertEqual(out.lines[-1], "Run-validity status: invalid.")
        self.assertEqual(len(out.lines), 8)

    def test_an_uncoded_exception_inside_the_chain_is_an_invalid_run_not_a_raise(self):
        """The frozen frozen-tree check raises IndexError on a failing `git status` with empty output; the run is invalid with
        the step's code and nothing is read or generated."""
        import subprocess

        self.build()
        calls = []
        real = subprocess.run

        def failing(cmd, *a, **kw):
            c = list(cmd)
            if c[:3] == ["git", "status", "--porcelain"] and "--untracked-files=all" not in c:
                return subprocess.CompletedProcess(cmd, 128, "", "")
            return real(cmd, *a, **kw)

        with Spies() as spies, mock.patch.object(CH.subprocess, "run", failing):
            out = RUNNER.confirmatory_run(self.root, entry=None, hooks=AT.Hooks(generate=lambda s: calls.append(s)))
        self.assertEqual(out.result.outcome, "invalid")
        self.assertEqual((out.result.failure.code, out.result.failure.stage), ("CHAIN_FROZEN_TREE", "chain"))
        self.assertEqual((spies.reads, calls), (0, []))
        self.assertEqual(out.lines[-1], "Run-validity status: invalid.")

    def test_a_failed_salt_precheck_is_an_invalid_run_before_any_attempt(self):
        out, spies, worlds = self.run_fake(salt_doc={"method": "x"}, record_doc={"method": "x"})
        self.assertEqual((out.result.failure.code, out.result.failure.stage), ("SALT_METHOD", "salt pre-check"))
        self.assertEqual((spies.reads, worlds.calls), (0, []))

    def test_a_failed_seed_check_is_an_invalid_run_before_any_attempt(self):
        self.build()
        calls = []
        with Spies() as spies, mock.patch.object(SEEDS.SeedTable, "from_salt", side_effect=ValueError("not distinct")):
            out = RUNNER.confirmatory_run(self.root, entry=None, hooks=AT.Hooks(generate=lambda s: calls.append(s)))
        self.assertEqual((out.result.failure.code, out.result.failure.stage), ("SEED_CHECK", "seeds"))
        self.assertEqual((spies.reads, calls), (0, []))

    def test_the_default_entry_is_the_runner_file(self):
        self.assertEqual(RUNNER.ENTRY.name, "runner.py")
        self.assertEqual(inspect.signature(RUNNER.confirmatory_run).parameters["entry"].default, RUNNER.ENTRY)

    def test_the_default_threshold_is_the_pinned_one_so_a_run_of_other_size_has_none(self):
        with self.assertRaises(ValueError):  # N = 2 has no pinned critical value: the run cannot decide
            self.run_fake(crit=None)


if __name__ == "__main__":
    unittest.main()
