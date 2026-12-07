"""F6, check 2 (PREREG_v0.6 section 6.1): the prespecified synthetic fixture of the H3 estimator's direction, built by hand.

Eight sources s0 .. s7 in four fixed pairs (s0, s1), (s2, s3), (s4, s5), (s6, s7): the even source of each pair is reliable (L's
degree 0.9), the odd one is not (0.3). Source s_k reports exactly one atom r0(e_a, e_b) (eight distinct ones); the rule
r1(X, Y) <- r0(X, Y) derives eight D claims that score as their reporter's degree; the four class claims c0(e_i) are OC claims with
the observed degree 0.9 whatever the sources do (the rule R1, c0(Y) <- r0(X, Y) and c0(X), only re-derives them at a degree
not above 0.9, so it changes no score; it is there so that the key of section 3.3 can be computed on the fixture: with no training
reports M_s = n_s = 0 for every source, and r_s^OC = k_s^OR = k_s^D = 1 for every source, all five features are constant, every
distance is 0 and the canonical first matching ((0,1), (2,3), (4,5), (6,7)) wins the tie). The claims of the reliable (even) sources are reference-correct, those of the odd
sources wrong; of the four OC claims e0 and e1 are correct, e2 and e3 wrong. No world, no truth function: the labels are written
down here.

By hand: for a choice with u unswapped pairs (u = 4 - the number of swapped pairs), the OR claims of the unswapped pairs keep their
order and those of the swapped pairs reverse. Of the 16 (correct, wrong) pairs u^2 are wins, 2 u (4 - u) are ties and (4 - u)^2
are losses, so AUC_OR = AUC_D = (u^2 + u (4 - u)) / 16 = u / 4, and AUC_OC = 1/2 (four tied scores): the macro-AUC is (1 + u) / 6. Identity (u = 4): 5/6; all four pairs
reversed (u = 0): 1/6; the mean over the 16 choices (the mean of u is 2): 1/2. Hence Delta_identity = 5/6 - 1/2 = 1/3 > 0 and
Delta_reverse = 1/6 - 1/2 = -1/3 < 0, with Delta_pi = AUC_pi - (1/16) sum_sigma AUC_sigma. The choice number c swaps pair j iff bit j
of c is set, so u(c) = 4 - popcount(c).
"""

from __future__ import annotations

from fractions import Fraction

from tesaron.atoms import Atom, build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow

__all__ = ["FixtureFold", "build", "expected_macro", "expected_sign"]

SOURCES = tuple(f"s{k}" for k in range(8))
MATCHING = ((0, 1), (2, 3), (4, 5), (6, 7))
ENTITIES = ("e0", "e1", "e2", "e3")
REPORTED = (("e0", "e1"), ("e0", "e2"), ("e0", "e3"), ("e1", "e0"), ("e1", "e2"), ("e1", "e3"), ("e2", "e0"), ("e2", "e1"))


class FixtureFold:
    """The plain data of the fixture fold."""

    def __init__(self):
        self.sources = SOURCES
        self.matching = MATCHING
        self.vocab = build_vocabulary(ENTITIES, 1, 2)
        self.rules = (
            Rule("R1", Literal("c0", ("Y",), Channel.POS), (Literal("r0", ("X", "Y"), Channel.POS), Literal("c0", ("X",), Channel.POS))),
            Rule("Rd", Literal("r1", ("X", "Y"), Channel.POS), (Literal("r0", ("X", "Y"), Channel.POS),)),
        )
        self.class_units = {
            Atom("c0", (e,)): MeaningUnit(Atom("c0", (e,)), Membership(0.9), Membership(0.0), (f"f{i}",), EpistemicStatus.OBSERVED)
            for i, e in enumerate(ENTITIES)
        }
        self.eval_reports = tuple(ReportRow(f"a{k}", SOURCES[k], Atom("r0", pair), Channel.POS) for k, pair in enumerate(REPORTED))
        self.train_reports = ()
        self.degrees = {s: (0.9 if k % 2 == 0 else 0.3) for k, s in enumerate(SOURCES)}  # L's degrees: the correct assignment

    def label(self, claim) -> bool:
        """The hand-written reference label of a claim (channel, atom)."""
        channel, atom = claim
        if atom.pred == "c0":
            return atom.args[0] in ("e0", "e1")
        reporter = {pair: k for k, pair in enumerate(REPORTED)}[atom.args]
        return reporter % 2 == 0


def build() -> FixtureFold:
    return FixtureFold()


def expected_macro(choice: int) -> Fraction:
    """The macro-AUC of choice number `choice` by the hand formula (1 + u) / 6, u = 4 - popcount(choice)."""
    u = 4 - bin(choice).count("1")
    return Fraction(1 + u, 6)


def expected_sign() -> dict:
    """{"identity": 1/3, "reverse": -1/3, "mean": 1/2}: the hand-computed Delta_identity, Delta_reverse and the aggregate."""
    return {"identity": Fraction(1, 3), "reverse": Fraction(-1, 3), "mean": Fraction(1, 2)}
