"""Task test 4: the gate must be able to fail. One defect at a time is patched in and an experiment of the condition
that should see it is run (N = 1,000, diagnostic namespace). The expected effects were written before the first run.

    1  degrees learned from B                        N1, experiment 1: C2 passes, its mean is beyond 4 standard errors
    2  the half of the reference left out, C2 = G(d) N7, experiment 1: C2 passes, its mean is beyond 4 standard errors
    2a the factor 1/2 forgotten, C2 = G(d) - G(r)    T, five pairs: the identity C2 = G(r)/2 is broken
    3  G with the opposite sign                      T, experiment 0: C2 of the first experiment does not pass
    4  the normal generator in place of B1           B1, experiment 0: the identity with r is broken
    5  K with the rules on in both arms              P1, experiment 0: K does not pass
    6  a reassignment that changes nothing           N2, experiment 1: raw G passes, its mean is beyond 4 standard errors

The experiments are run without the slow way (the slow-way line of the judgement is therefore not looked at). Defect 5
takes the longest and runs in a second process while the others run here; no third process is started.
EV4_SHOW=1 prints which lines of the judgement failed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from evaluation import arms, gate, ranking
from evaluation import pair as P
from tests import test_ev4_common as common

from worldgen import gates, spec2

DEV = common.KW
ROOT = Path(__file__).resolve().parent.parent
CHILD = "--k-with-rules-in-both-arms"
_child = None


def k_with_rules_in_both_arms() -> dict:
    """Defect 5: the arm without rules is learned with them."""
    original = arms.learn

    def learn(system_input_A, arm, ways):
        return original(system_input_A, "rules" if arm == "no_rules" else arm, ways)

    with mock.patch.object(arms, "learn", learn):
        return gate.experiment("p1", 0, slow=False, **DEV)


def setUpModule():
    global _child
    _child = subprocess.Popen([sys.executable, "-B", "-m", "tests.test_ev4_defects", CHILD], cwd=ROOT,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def tearDownModule():
    if _child is not None and _child.poll() is None:
        _child.kill()
        _child.communicate()


class TheGateCanFail(unittest.TestCase):
    def failed_lines(self, name: str, record: dict) -> set:
        """{(condition, kind, what)} of the lines that the gate's judgement of this record fails."""
        self.assertGreaterEqual(record["eligible"], 990)  # else there would be no decision to speak of
        judged = gate.judge([record])
        self.assertFalse(judged["passed"])
        failed = {(line["condition"], line["kind"], line["what"]) for line in judged["lines"]
                  if not line["ok"] and line["kind"] != "slow_way"}
        if os.environ.get("EV4_SHOW"):
            print(f"\n{name}: {sorted(failed)}", file=sys.stderr)
            for condition, found in record["conditions"].items():
                print(f"  {condition}: passes {found['passes']}, identity {found.get('identity')}", file=sys.stderr)
        return failed

    def test_1_degrees_learned_from_b(self):
        with mock.patch.object(P, "_learning_input", lambda pair: pair.B.system_input):
            made = gate.experiment("n1", 1, slow=False, **DEV)
        self.assertIs(made["conditions"]["N1"]["passes"]["C2"], True)
        self.assertIn(("N1", "drift", "C2"), self.failed_lines("degrees from B", made))

    def test_2_the_half_of_the_reference_left_out(self):
        with mock.patch.object(P, "_c_value", lambda value, reference: value):
            made = gate.experiment("normal", 1, conditions=("N7",), slow=False, **DEV)
        self.assertIs(made["conditions"]["N7"]["passes"]["C2"], True)
        self.assertIn(("N7", "drift", "C2"), self.failed_lines("half of the reference left out", made))

    def test_2a_the_factor_one_half_forgotten(self):
        observations = []
        with mock.patch.object(P, "_c_value", lambda value, reference: value - reference):
            for seed in range(5):
                made = gate.make_pair("normal", seed, **DEV)
                out = gate.pair_values("normal", made, seed, conditions=("T",), **DEV)
                observations.append(gate.observe("normal", made, out, conditions=("T",)))
        record = gate.record_values("normal", 0, range(5), observations, None, conditions=("T",))
        self.assertIs(record["conditions"]["T"]["identity"], False)
        self.assertIn(("T", "identity", "identity"),
                      {(l["condition"], l["kind"], l["what"]) for l in gate.judge([record])["lines"] if not l["ok"]})

    def test_3_g_with_the_opposite_sign(self):
        original = ranking.G
        with mock.patch.object(ranking, "G", lambda degrees, accuracies: -original(degrees, accuracies)):
            made = gate.experiment("normal", 0, conditions=("T",), slow=False, **DEV)
        self.assertIs(made["conditions"]["T"]["passes"]["C2"], False)
        self.assertIn(("T", "required", "C2"), self.failed_lines("G with the opposite sign", made))

    def test_4_the_normal_generator_in_place_of_b1(self):
        def normal(seed, g, J, *, namespace, prefix):
            return spec2.generate_pair(seed, g, J, namespace=namespace, prefix=prefix)

        with mock.patch.object(gates, "b1_pair", normal):
            made = gate.experiment("b1", 0, slow=False, **DEV)
        self.assertIs(made["conditions"]["B1"]["identity"], False)
        self.assertIn(("B1", "identity", "identity"), self.failed_lines("normal generator for B1", made))

    def test_5_k_with_the_rules_on_in_both_arms(self):
        out, err = _child.communicate(timeout=1800)
        self.assertEqual(_child.returncode, 0, err)
        made = json.loads(out)
        self.assertIs(made["conditions"]["P1"]["passes"]["K"], False)
        self.assertIn(("P1", "required", "K"), self.failed_lines("rules on in both arms", made))

    def test_6_a_reassignment_that_changes_nothing(self):
        with mock.patch.object(gate, "draw_n2", lambda seed, **where: (None, tuple(range(8)))):
            made = gate.experiment("normal", 1, conditions=("N2",), slow=False, **DEV)
        self.assertIs(made["conditions"]["N2"]["passes"]["G"], True)
        self.assertIn(("N2", "drift", "G"), self.failed_lines("identity reassignment", made))


if __name__ == "__main__":
    if sys.argv[1:] == [CHILD]:
        sys.stdout.write(json.dumps(k_with_rules_in_both_arms()))
    else:
        unittest.main()
