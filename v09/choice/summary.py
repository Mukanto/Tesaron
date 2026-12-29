"""The statistics of the records and the rule of SPEC_v0.9_S16F.md, section 4. Exact fractions; floats for display only.

Step 1: S-16 holds the place; S-16F takes it if for G and for Delta the mean of (S-16F - S-16 - 1/100 of rho) passes the
frozen one-sided t test at 0.05, as "clearly better" in `explore.summary`. Step 2: the holder "enter"s if t >= 3 for
G - G(rho)/2 and for Delta - Delta(rho)/2, otherwise "stop", both decided in exact fractions. All statistics are over the
eligible pairs.
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

from evaluation import verdict  # noqa: E402  (path set up by locate)

from explore.summary import (ENTER_T, MEASURES, QUARTERS, _clearly, _column, _line, _minus, _number, statistics,
                             t_at_least)

from choice import records

__all__ = ["CHALLENGER", "HOLDER", "render", "rule", "summarise", "write_summary"]

HOLDER, CHALLENGER = "s16", "s16f"
WEIGHTED = ("s16", "s16f")
# paired differences besides S-16F minus every other estimator
ALSO = (("s14rf", "s14r"), ("s14f", "s14"))
NOT_REFERENCE = tuple(name for name in records.VECTORS if name != records.REFERENCE)


def _half(rows: list, name: str, quantity: str) -> list:
    return _minus(_column(rows, name, quantity), _column(rows, records.REFERENCE, quantity), Fraction(1, 2))


def rule(rows: list) -> dict:
    """The rule on the eligible pairs with copying on. Without a verdict if their number lies outside the table of
    critical values."""
    try:
        tests = {quantity: _clearly(rows, CHALLENGER, HOLDER, quantity) for quantity in MEASURES}
    except verdict.NoVerdict as reason:
        return {"holder": None, "decision": None, "no_verdict": str(reason)}
    takes = all(tests[quantity]["passed"] for quantity in MEASURES)
    holder, other = (CHALLENGER, HOLDER) if takes else (HOLDER, CHALLENGER)
    enters = all(t_at_least(_half(rows, holder, quantity), ENTER_T) for quantity in MEASURES)
    return {"tests": tests, "takes_the_place": takes, "holder": holder, "decision": "enter" if enters else "stop",
            "holder_minus_half_rho": {q: statistics(_half(rows, holder, q)) for q in MEASURES},
            "other": other,
            "other_minus_half_rho": {q: statistics(_half(rows, other, q)) for q in MEASURES}}


# ------------------------------------------------------------------------------------------------ description
def _vectors(rows: list) -> dict:
    reference = {quantity: _column(rows, records.REFERENCE, quantity) for quantity in MEASURES}
    out = {}
    for name in records.VECTORS:
        entry = {}
        for quantity in MEASURES:
            values = _column(rows, name, quantity)
            half = _half(rows, name, quantity)
            entry[quantity] = statistics(values)
            entry[f"{quantity}_minus_half_rho"] = statistics(half)
            below = sum(reference[quantity], Fraction(0))
            for label, column in ((quantity, values), (f"{quantity}_minus_half_rho", half)):
                ratio = sum(column, Fraction(0)) / below if below else None
                entry[f"ratio_{label}"] = None if ratio is None else str(ratio)
                entry[f"ratio_{label}_float"] = None if ratio is None else float(ratio)
        for part in ("delta_or", "delta_d"):
            entry[part] = statistics(_column(rows, name, part))
        out[name] = entry
    return out


def _difference(rows: list, later: str, earlier: str) -> dict:
    return {q: statistics(_minus(_column(rows, later, q), _column(rows, earlier, q))) for q in MEASURES}


def _differences(rows: list) -> dict:
    """S-16F minus every other estimator, and the two fact-level estimators minus their forerunners."""
    listed = [(CHALLENGER, other) for other in NOT_REFERENCE if other != CHALLENGER] + list(ALSO)
    return {f"{a}-{b}": _difference(rows, a, b) for a, b in listed}


def _mean(values: list) -> dict:
    mean = sum(values, Fraction(0)) / len(values) if values else None
    return {"count": len(values), "mean": None if mean is None else str(mean),
            "mean_float": None if mean is None else float(mean)}


def _group(found: list) -> dict:
    """The weights of some source pairs; a pair without an agreement has no weight."""
    return {"pairs": len(found),
            "weight": {name: _mean([Fraction(p["weight"][name]) for p in found if p["weight"][name] is not None])
                       for name in WEIGHTED}}


def _sources(rows: list) -> dict:
    found = [p for r in rows for p in r["pairs"]]
    active = [p for p in found if p["active"]]
    return {"active": _group(active), "other": _group([p for p in found if not p["active"]]),
            "active_by_quarter": {label: _group([p for p in active if p["quarter"] == number])
                                  for number, label in enumerate(QUARTERS)}}


def _median(values: list) -> Fraction:
    ordered = sorted(values)
    middle = len(ordered) // 2
    return Fraction(ordered[middle] + ordered[~middle], 2)


def _steps(rows: list) -> dict:
    out = {}
    for name in records.ESTIMATORS:
        steps = [r["steps"][name] for r in rows if r["steps"][name] is not None]
        if not steps:
            continue  # S-13 has no iteration
        out[name] = {"median": str(_median(steps)), "median_float": float(_median(steps)), "largest": max(steps),
                     "at_limit": sum(bool(r["at_limit"][name]) for r in rows)}
    return out


def _facts(rows: list) -> dict:
    """The mean last pi of S-16F of the class facts that are wrong and of those that are right."""
    found = [f for r in rows for f in r["facts"]]
    return {label: _mean([Fraction(float(f["pi"])) for f in found if f["wrong"] is wrong])
            for label, wrong in (("wrong", True), ("right", False))}


def _version_summary(every: list, rows: list) -> dict:
    return {"eligible": len(rows), "dropped": len(every) - len(rows),
            "vectors": _vectors(rows), "differences": _differences(rows), "source_pairs": _sources(rows),
            "pairs_with_a_degree_below_half": {
                name: sum(any(Fraction(v) < Fraction(1, 2) for v in r["degrees"][name].values()) for r in rows)
                for name in NOT_REFERENCE},
            "degrees_below_a_low_class_membership": {name: sum(r["below_low"][name] for r in rows)
                                                     for name in records.VECTORS},
            "steps": _steps(rows), "facts": _facts(rows)}


def summarise(every_record: list) -> dict:
    """The summary of the records, for copying on and off separately, over the eligible pairs; the rule on the pairs with
    copying on."""
    sys.set_int_max_str_digits(0)  # exact means over 1,000 pairs can be long
    out = {"records": len(every_record)}
    rows_of = {}
    for version in records.VERSIONS:
        every = [r[version] for r in every_record]
        rows_of[version] = [entry for entry in every if entry["eligible"]]
        out[version] = _version_summary(every, rows_of[version])
    both = [r for r in every_record if r["on"]["eligible"] and r["off"]["eligible"]]
    out["on_minus_off"] = {"estimator": CHALLENGER, "pairs": len(both), "values": {
        q: statistics(_minus(_column([r["on"] for r in both], CHALLENGER, q),
                             _column([r["off"] for r in both], CHALLENGER, q))) for q in MEASURES}}
    out["rule"] = rule(rows_of["on"])
    return out


# ------------------------------------------------------------------------------------------------ the text
def _weights(name: str, group: dict) -> str:
    return (f"  {name:<18} pairs {group['pairs']:>5}" + "".join(
        f"  weight {key} {_number(entry['mean_float'])} ({entry['count']} pairs)"
        for key, entry in group["weight"].items()))


def _render_version(version: str, entry: dict) -> list:
    lines = ["", f"=== copying {version}: eligible {entry['eligible']}, dropped {entry['dropped']} ==="]
    for name, found in entry["vectors"].items():
        lines += ["", name]
        for quantity in MEASURES:
            for label, key in ((quantity, quantity), (f"{quantity} - half rho", f"{quantity}_minus_half_rho")):
                lines.append(_line(label, found[key]) + f"  ratio to rho {_number(found[f'ratio_{key}_float'])}")
        lines += [_line("Delta part OR", found["delta_or"]), _line("Delta part D", found["delta_d"])]
    lines += ["", "paired differences: mean (se, t)"]
    for name, found in entry["differences"].items():
        lines.append(f"  {name:<12}" + "".join(
            f"  {q} {_number(found[q]['mean_float'])} ({_number(found[q]['se'])}, {_number(found[q]['t'])})"
            for q in MEASURES))
    pairs = entry["source_pairs"]
    lines += ["", "source pairs", _weights("with a copier", pairs["active"]),
              _weights("without a copier", pairs["other"])]
    lines += [_weights(f"copier c {label}", group) for label, group in pairs["active_by_quarter"].items()]
    lines += ["", "pairs with a degree below 1/2: "
              + ", ".join(f"{k} {v}" for k, v in entry["pairs_with_a_degree_below_half"].items()),
              "degrees below a low class membership of B: "
              + ", ".join(f"{k} {v}" for k, v in entry["degrees_below_a_low_class_membership"].items()),
              "", "steps"]
    lines += [f"  {name:<8} median {found['median_float']:g}  largest {found['largest']}  "
              f"at the limit {found['at_limit']}" for name, found in entry["steps"].items()]
    lines += ["", "mean last pi of s16f"]
    lines += [f"  facts that are {label:<6} {_number(found['mean_float'])} ({found['count']} facts)"
              for label, found in entry["facts"].items()]
    return lines


def _render_rule(found: dict) -> list:
    lines = ["", "=== the rule (pairs with copying on) ===", f"step 1: {HOLDER} holds the place"]
    if found["holder"] is None:
        return lines + [f"no verdict: {found['no_verdict']}"]
    for quantity, test in found["tests"].items():
        lines.append(f"  {CHALLENGER} - {HOLDER} - rho/100, {quantity:<6} n {test['n']}  "
                     f"mean {_number(test['mean_float'])}  t {_number(test['t'])}  critical {test['critical']:.6f}  "
                     f"{'passes' if test['passed'] else 'does not pass'}")
    lines.append(f"holder: {found['holder']}")
    lines += [_line(f"{q} - half rho", value) for q, value in found["holder_minus_half_rho"].items()]
    lines.append(f"step 2: {found['decision']}")
    lines += ["", f"without influence, {found['other']}:"]
    lines += [_line(f"{q} - half rho", value) for q, value in found["other_minus_half_rho"].items()]
    return lines


def render(summary: dict) -> str:
    lines = [f"records {summary['records']}", f"prefix {summary['prefix']}"]
    for version in records.VERSIONS:
        lines += _render_version(version, summary[version])
    on_off = summary["on_minus_off"]
    lines += ["", f"=== {on_off['estimator']} with copying minus without, {on_off['pairs']} pairs ==="]
    lines += [_line(q, found) for q, found in on_off["values"].items()]
    lines += _render_rule(summary["rule"])
    lines += ["", "code of the records"]
    lines += [f"  {digest}  {name}" for name, digest in sorted(summary["code_sha256"].items())]
    return "\n".join(lines) + "\n"


def write_summary(directory: Path, prefix: str = records.PREFIX) -> None:
    found = records.load_records(directory, prefix)
    summary = {**summarise(found), "prefix": prefix, "code_sha256": found[0]["code_sha256"],
               "code_sha256_of_the_summary": records.code_hashes()}
    records.write_atomically(directory / "SUMMARY.json", json.dumps(summary, sort_keys=False, indent=1) + "\n")
    records.write_atomically(directory / "SUMMARY.txt", render(summary))
