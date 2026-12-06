"""Fixtures of the independent-implementation tests: a tiny hand-built world whose S-12 estimates, scores and groups were worked out
by hand, and one real development world's truth-free record (cached). No labels, no truth function."""

from __future__ import annotations

from audit.v06.outer import WorldInputs
from tesaron.atoms import Atom, build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow

POS, NEG = Channel.POS, Channel.NEG
VOCAB = build_vocabulary(("e0", "e1"), 1, 3)  # c0(e0), c0(e1), r0..r2 on (e0, e1) and (e1, e0)
RULES = (
    Rule("Ra", Literal("r1", ("X", "Y"), POS), (Literal("r0", ("X", "Y"), POS),)),
    Rule("Rb", Literal("r1", ("X", "Y"), NEG), (Literal("r1", ("X", "Y"), POS), Literal("c0", ("X",), POS))),
)
SOURCES = ("s0", "s1")


def atom(pred: str, *args: str) -> Atom:
    return Atom(pred, args)


R0_01, R0_10, R1_01, R1_10 = atom("r0", "e0", "e1"), atom("r0", "e1", "e0"), atom("r1", "e0", "e1"), atom("r1", "e1", "e0")
C0_E0, C0_E1 = atom("c0", "e0"), atom("c0", "e1")


def class_units(status=EpistemicStatus.OBSERVED, mu_e0=0.9) -> dict:
    return {
        C0_E0: MeaningUnit(C0_E0, Membership(mu_e0), Membership(0.0), ("f0",), status),
        C0_E1: MeaningUnit(C0_E1, Membership(0.3), Membership(0.0), ("f1",), status),  # below alpha_e = 0.7: no class fact
    }


def report(row_id: str, source: str, a: Atom, polarity=POS) -> ReportRow:
    return ReportRow(row_id, source, a, polarity)


# a1: s0 reports r0(e0,e1); a2: s1 reports r0(e1,e0); a3: s1 reports r1(e0,e1); a4: s1 reports r0(e0,e1) again (same fact as a1)
A1, A2, A3, A4 = (report("a1", "s0", R0_01), report("a2", "s1", R0_10), report("a3", "s1", R1_01), report("a4", "s1", R0_01))


def tiny_inputs(reports) -> WorldInputs:
    return WorldInputs(reports=tuple(reports), class_units=class_units(), rules=RULES, vocab=VOCAB, sources=SOURCES)


_REAL: dict = {}


def real_record():
    """(i, WorldRecord) of the first valid development world at omega = 1.00 (cached); truth-free."""
    if "x" not in _REAL:
        from audit.v06.confirm.pipeline import build_world_record
        from tests.test_v06_common import dev_worlds

        i, _, _, _, inputs = dev_worlds(1, 1.0)[0]
        _REAL["x"] = (i, build_world_record(inputs, 720000 + i))
    return _REAL["x"]


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
