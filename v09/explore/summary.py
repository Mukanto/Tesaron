"""The statistics of the records and the rules of choice (SPEC, section 5). Exact fractions; floats for display only.

The test of "clearly better" is the frozen decision of the study, `evaluation.verdict.test` of v0.7: one-sided, mean > 0,
n mean^2 >= t_crit^2 variance with the pinned critical value of n - 1 degrees of freedom; zero variance never passes,
equality passes. The claim limits (t >= 3, t > 1.75) are decided in exact fractions as well.
"""

from __future__ import annotations

import json
import math
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from evaluation import critical, verdict  # noqa: E402  (path set up by locate)

from explore import records

__all__ = ["ALPHA", "ASK_T", "CANDIDATES", "COMPETITORS", "ENTER_T", "MARGIN", "choose", "claims", "main_claim",
           "render", "second_claim", "summarise", "write_summary"]

ALPHA = 0.05  # one-sided, of "clearly better"
MARGIN = Fraction(1, 100)  # of the reference's value
CANDIDATES = ("s15", "s16", "s17")  # from simple to complex: the first holds the place
COMPETITORS = ("s14", "s14r", "s15c")  # of the second claim
ENTER_T, ASK_T = Fraction(3), Fraction(7, 4)
MEASURES = ("G", "Delta")
QUARTERS = ("[0, 1/4)", "[1/4, 1/2)", "[1/2, 3/4)", "[3/4, 1]")


# ------------------------------------------------------------------------------------------------ moments
def moments(values: list) -> tuple:
    """(mean, variance of the mean), exact."""
    n = len(values)
    if n < 2:
        raise records.Refused("fewer than two eligible pairs")
    common = math.lcm(*{v.denominator for v in values})
    numerators = [v.numerator * (common // v.denominator) for v in values]
    total = sum(numerators)
    spread = n * sum(a * a for a in numerators) - total * total
    return Fraction(total, n * common), Fraction(spread, n * n * (n - 1) * common * common)


def _t(mean: Fraction, of_mean: Fraction) -> float | None:
    """None if the standard error is zero."""
    return math.copysign(math.sqrt(mean * mean / of_mean), mean) if of_mean else None


def statistics(values: list) -> dict:
    mean, of_mean = moments(values)
    return {"mean": str(mean), "variance_of_mean": str(of_mean), "mean_float": float(mean),
            "se": math.sqrt(of_mean), "t": _t(mean, of_mean)}


def t_at_least(values: list, limit: Fraction) -> bool:
    """t >= limit (limit > 0), decided in exact fractions."""
    mean, of_mean = moments(values)
    return mean > 0 and mean ** 2 >= limit ** 2 * of_mean


def t_above(values: list, limit: Fraction) -> bool:
    mean, of_mean = moments(values)
    return mean > 0 and mean ** 2 > limit ** 2 * of_mean


# ------------------------------------------------------------------------------------------------ the choice
def _column(rows: list, vector: str, quantity: str) -> list:
    return [Fraction(r["values"][vector][quantity]) for r in rows]


def _minus(first: list, second: list, factor: Fraction = Fraction(1)) -> list:
    return [a - factor * b for a, b in zip(first, second, strict=True)]


def _clearly(rows: list, new: str, holder: str, quantity: str) -> dict:
    """The test of new - holder - 1/100 of the reference's value, over the pairs."""
    values = _minus(_minus(_column(rows, new, quantity), _column(rows, holder, quantity)),
                    _column(rows, records.REFERENCE, quantity), MARGIN)
    found = verdict.test(values, ALPHA)
    return {"n": found.n, "mean": str(found.mean), "variance": str(found.variance), "mean_float": float(found.mean),
            "t": None if math.isnan(found.t) else found.t,
            "critical": float(critical.critical_value(ALPHA, found.n - 1)), "passed": found.passed}


def choose(rows: list) -> dict:
    """The holder after every step on the given eligible pairs (values of copying on). Raises `verdict.NoVerdict` if
    the number of pairs lies outside the table of critical values."""
    holder = CANDIDATES[0]
    steps = [{"step": 1, "holder": holder}]
    for number, challenger in enumerate(CANDIDATES[1:], start=2):
        tests = {quantity: _clearly(rows, challenger, holder, quantity) for quantity in MEASURES}
        takes = all(tests[quantity]["passed"] for quantity in MEASURES)
        steps.append({"step": number, "challenger": challenger, "against": holder, "tests": tests,
                      "takes_the_place": takes, "holder": challenger if takes else holder})
        holder = steps[-1]["holder"]
    return {"chosen": holder, "steps": steps}


def main_claim(c2: list, c4: list) -> str:
    """c2, c4: G - G(rho) / 2 and Delta - Delta(rho) / 2 of the chosen candidate, per pair."""
    if t_at_least(c2, ENTER_T) and t_at_least(c4, ENTER_T):
        return "enter"
    if t_above(c2, ASK_T) and t_above(c4, ASK_T):
        return "ask"
    return "stop"


def second_claim(differences: list) -> str:
    """differences: the six lists chosen - competitor, both measures."""
    if len(differences) != len(COMPETITORS) * len(MEASURES):
        raise ValueError("the second claim needs six comparisons")
    return "enter" if all(t_at_least(values, ENTER_T) for values in differences) else "drop"


def claims(rows: list, chosen: str) -> dict:
    half = {quantity: _minus(_column(rows, chosen, quantity), _column(rows, records.REFERENCE, quantity),
                             Fraction(1, 2)) for quantity in MEASURES}
    differences = {f"{chosen}-{other}": {q: _minus(_column(rows, chosen, q), _column(rows, other, q))
                                         for q in MEASURES} for other in COMPETITORS}
    return {"main_claim": main_claim(half["G"], half["Delta"]),
            "main_claim_values": {q: statistics(half[q]) for q in MEASURES},
            "second_claim": second_claim([values for entry in differences.values() for values in entry.values()]),
            "second_claim_values": {name: {q: statistics(values) for q, values in entry.items()}
                                    for name, entry in differences.items()}}


# ------------------------------------------------------------------------------------------------ description
def _estimators(rows: list) -> dict:
    reference = {quantity: _column(rows, records.REFERENCE, quantity) for quantity in MEASURES}
    out = {}
    for name in records.VECTORS:
        entry = {}
        for quantity in MEASURES:
            values = _column(rows, name, quantity)
            entry[quantity] = statistics(values)
            below = sum(reference[quantity], Fraction(0))
            ratio = sum(values, Fraction(0)) / below if below else None
            entry[f"ratio_{quantity}"] = None if ratio is None else str(ratio)
            entry[f"ratio_{quantity}_float"] = None if ratio is None else float(ratio)
            entry[f"{quantity}_minus_half_rho"] = statistics(_minus(values, reference[quantity], Fraction(1, 2)))
        for part in ("delta_or", "delta_d"):
            entry[part] = statistics(_column(rows, name, part))
        out[name] = entry
    return out


def _differences(rows: list) -> dict:
    """Every pair of estimators, the later minus the earlier."""
    return {f"{b}-{a}": {q: statistics(_minus(_column(rows, b, q), _column(rows, a, q))) for q in MEASURES}
            for a, b in combinations(records.ESTIMATORS, 2)}


def _group(found: list) -> dict:
    """Filtering and weights of some source pairs; a pair without an agreement has no weight."""
    out = {"pairs": len(found), "left_out": {name: sum(p["left_out"][name] for p in found) for name in ("s15", "s15c")},
           "mean_weight": {}}
    for name in ("s16", "s17"):  # s16 as a fraction, s17 as the float of its last step
        weights = [Fraction(p["weight"][name]) for p in found if p["weight"][name] is not None]
        mean = sum(weights, Fraction(0)) / len(weights) if weights else None
        out["mean_weight"][name] = {"pairs": len(weights), "mean": None if mean is None else str(mean),
                                    "mean_float": None if mean is None else float(mean)}
    return out


def _sources(rows: list) -> dict:
    found = [p for r in rows for p in r["pairs"]]
    active = [p for p in found if p["active"]]
    return {"active": _group(active), "other": _group([p for p in found if not p["active"]]),
            "active_by_quarter": {label: _group([p for p in active if p["quarter"] == number])
                                  for number, label in enumerate(QUARTERS)}}


def summarise(every_record: list) -> dict:
    """The summary of the records, for copying on and off separately, over the eligible pairs; the choice on the pairs
    with copying on."""
    sys.set_int_max_str_digits(0)  # exact means over 1,000 pairs can be long
    out = {"records": len(every_record)}
    rows_of = {}
    for version in records.VERSIONS:
        every = [r[version] for r in every_record]
        rows = rows_of[version] = [entry for entry in every if entry["eligible"]]
        out[version] = {
            "eligible": len(rows), "dropped": len(every) - len(rows),
            "estimators": _estimators(rows), "differences": _differences(rows),
            "source_pairs": _sources(rows),
            "at_limit": {name: sum(bool(r["at_limit"][name]) for r in every) for name in records.ESTIMATORS},
            "degrees_below_a_low_class_membership": {name: sum(r["below_low"][name] for r in every)
                                                     for name in records.VECTORS}}
    try:
        selection = choose(rows_of["on"])
    except verdict.NoVerdict as reason:
        out["selection"] = {"chosen": None, "no_verdict": str(reason)}
        return out
    out["selection"] = {**selection, **claims(rows_of["on"], selection["chosen"])}
    return out


# ------------------------------------------------------------------------------------------------ the text
def _number(value) -> str:
    return "undefined" if value is None else f"{value:.6f}"


def _line(name: str, entry: dict) -> str:
    return (f"  {name:<22} mean {_number(entry['mean_float'])}  se {_number(entry['se'])}  "
            f"t {_number(entry['t'])}")


def _weight(entry: dict) -> str:
    return f"{_number(entry['mean_float'])} ({entry['pairs']} pairs)"


def _group_line(name: str, group: dict) -> str:
    return (f"  {name:<18} pairs {group['pairs']:>5}  left out s15 {group['left_out']['s15']:>5}  "
            f"s15c {group['left_out']['s15c']:>5}  weight s16 {_weight(group['mean_weight']['s16'])}  "
            f"s17 {_weight(group['mean_weight']['s17'])}")


def _render_version(version: str, entry: dict) -> list:
    lines = ["", f"=== copying {version}: eligible {entry['eligible']}, dropped {entry['dropped']} ==="]
    for name, found in entry["estimators"].items():
        lines += ["", name]
        for quantity in MEASURES:
            lines += [_line(quantity, found[quantity]) + f"  ratio to rho {_number(found[f'ratio_{quantity}_float'])}",
                      _line(f"{quantity} - half rho", found[f"{quantity}_minus_half_rho"])]
        lines += [_line("Delta part OR", found["delta_or"]), _line("Delta part D", found["delta_d"])]
    lines += ["", "paired differences: mean (se, t)"]
    for name, found in entry["differences"].items():
        lines.append(f"  {name:<10}" + "".join(
            f"  {q} {_number(found[q]['mean_float'])} ({_number(found[q]['se'])}, {_number(found[q]['t'])})"
            for q in MEASURES))
    pairs = entry["source_pairs"]
    lines += ["", "source pairs", _group_line("active", pairs["active"]), _group_line("other", pairs["other"])]
    lines += [_group_line(f"active c {label}", group) for label, group in pairs["active_by_quarter"].items()]
    lines += ["", "ended at the step limit: " + ", ".join(f"{k} {v}" for k, v in entry["at_limit"].items()),
              "degrees below a low class membership of B: "
              + ", ".join(f"{k} {v}" for k, v in entry["degrees_below_a_low_class_membership"].items())]
    return lines


def _render_selection(selection: dict) -> list:
    lines = ["", "=== choice of the candidate (pairs with copying on) ==="]
    if selection["chosen"] is None:
        return lines + [f"no verdict: {selection['no_verdict']}"]
    for step in selection["steps"]:
        if step["step"] == 1:
            lines.append(f"step 1: {step['holder']} holds the place")
            continue
        lines.append(f"step {step['step']}: {step['challenger']} against {step['against']} -> holder {step['holder']}")
        for quantity, found in step["tests"].items():
            lines.append(f"  {quantity:<6} n {found['n']}  mean {_number(found['mean_float'])}  "
                         f"t {_number(found['t'])}  critical {found['critical']:.6f}  "
                         f"{'passes' if found['passed'] else 'does not pass'}")
    lines += ["", f"chosen: {selection['chosen']}", f"main_claim: {selection['main_claim']}"]
    lines += [_line(f"{q} - half rho", found) for q, found in selection["main_claim_values"].items()]
    lines.append(f"second_claim: {selection['second_claim']}")
    lines += [_line(f"{name} {q}", found) for name, entry in selection["second_claim_values"].items()
              for q, found in entry.items()]
    return lines


def render(summary: dict) -> str:
    lines = [f"records {summary['records']}", f"prefix {summary['prefix']}"]
    for version in records.VERSIONS:
        lines += _render_version(version, summary[version])
    lines += _render_selection(summary["selection"])
    lines += ["", "code of the records"]
    lines += [f"  {digest}  {name}" for name, digest in sorted(summary["code_sha256"].items())]
    return "\n".join(lines) + "\n"


def write_summary(directory: Path, prefix: str = records.PREFIX) -> None:
    found = records.load_records(directory, prefix)
    summary = {**summarise(found), "prefix": prefix, "code_sha256": found[0]["code_sha256"],
               "code_sha256_of_the_summary": records.code_hashes()}
    records.write_atomically(directory / "SUMMARY.json", json.dumps(summary, sort_keys=False, indent=1) + "\n")
    records.write_atomically(directory / "SUMMARY.txt", render(summary))
