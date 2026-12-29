"""The descriptive tables of v0.9 from the results of the pairs (PREREG_v0.9, section 5). Nothing here carries a
verdict.

The input is one `values.Result` per proposed pair, as `values.evaluate` returns it. Every value is exact; the pairs are
the eligible ones; comparisons are differences within pairs; no ratio of a single pair is formed: the only ratios are
ratios of means, undefined if the mean of the reference is not positive. The entries, the intervals, the heading and
`as_json` are those of the frozen `evaluation.tables`.
"""

from __future__ import annotations

import math
import sys
from fractions import Fraction

import locate  # noqa: F401  (the path to the frozen repository)

from evaluation import tables as frozen  # noqa: E402

from finding.values import ARMS  # noqa: E402

__all__ = ["ARMS", "CONTRASTS", "HEADING", "RANGES", "RATIO_ARMS", "as_json", "build", "render"]

HEADING = frozen.HEADING
REFERENCE = "rho"
RATIO_ARMS = ("s16f", "s14rf", "s14f", "s13", "s14", "s14r", "s15c", "s15", "s16", "s17", "own")
CONTRASTS = ("s14rf", "s14f", "s14", "s14r", "s15c", "s16")  # S-16F minus each of them
LOWER, UPPER = Fraction(2, 3), Fraction(4, 3)  # of the sum of the two copying shares
RANGES = (("below", "kopyalama paylarının toplamı 2/3'ün altında"),
          ("middle", "kopyalama paylarının toplamı 2/3 ile 4/3 arasında (uçlar dahil)"),
          ("above", "kopyalama paylarının toplamı 4/3'ün üstünde"))
_VERSIONS = (("on", "kopyalı"), ("off", "kopyasız"))
_MEASURES = (("G", "G"), ("Delta", "Δ"))
_GROUPS = (("copier", True, "kopyalayanı olan kaynak çiftleri"),
           ("other", False, "kopyalayanı olmayan kaynak çiftleri"))
_STEPPED = ("s16f", "s14rf")
_ARM = {"s16f": "S-16F", "rho": "gerçek güvenilirlikler", "s14rf": "S-14RF (yalnız kural denetimleri)",
        "s14f": "S-14F (uyuşmalar tam sayılır)", "s13": "S-13 (basit sayım)", "s14": "S-14 (tartan kestirici)",
        "s14r": "S-14R", "s15c": "S-15C", "s15": "S-15", "s16": "S-16", "s17": "S-17",
        "own": "kişisel güvenilirlikler", "count": "yalnız rapor sayısına dayalı dereceler", "equal": "eşit"}
_MEDIAN = "_steps_median"  # the key ending of the entries whose value is an integer or a half


def _count(key: str, label: str, value) -> dict:
    return {"key": key, "label": label, "value": value}


def _median(values: list):
    """The median of integers, a Fraction; None without a value."""
    if not values:
        return None
    ordered = sorted(values)
    return Fraction(ordered[(len(ordered) - 1) // 2] + ordered[len(ordered) // 2], 2)


def _mean(values: list):
    """The exact mean over one common denominator (the weights have large and different ones); None without a value."""
    if not values:
        return None
    common = math.lcm(*{v.denominator for v in values})
    return Fraction(sum(v.numerator * (common // v.denominator) for v in values), common * len(values))


def _range(copy_sum: Fraction) -> str:
    if copy_sum < LOWER:
        return "below"
    return "middle" if copy_sum <= UPPER else "above"


def _column(versions: list, arm: str, name: str) -> list:
    if name in ("G", "M"):
        return [getattr(v.arms[arm], name) for v in versions]
    return [v.arms[arm].delta[name] for v in versions]


def _ratio(key: str, label: str, numerator: list, denominator: list) -> dict:
    """The ratio of the two means; undefined if the mean of the reference is not positive (or there is no pair)."""
    out = frozen._ratio(key, label, numerator, denominator)
    if not sum(denominator, Fraction(0)) > 0:
        out["ratio"] = None
    return out


def _ratios(prefix: str, shown: str, versions: list) -> list:
    return [_ratio(f"{prefix}_{name}_{arm}", f"{of}: ortalamaların oranı ({_ARM[arm]} / gerçek), {shown}",
                   _column(versions, arm, name), _column(versions, REFERENCE, name))
            for arm in RATIO_ARMS for name, of in _MEASURES]


def _arm_sections(version: str, shown: str, versions: list) -> list:
    def entries(name: str, of: str) -> list:
        return [frozen._entry(f"{version}_{name}_{arm}", f"{of}, {_ARM[arm]}", _column(versions, arm, name))
                for arm in ARMS]

    of_auc = [frozen._entry(f"{version}_{name}_{arm}", f"{part}, {_ARM[arm]}", _column(versions, arm, name))
              for arm in ARMS for name, part in (("auc_or", "OR"), ("auc_d", "D"))]
    return [(f"G, {shown}", entries("G", "G")), (f"M, {shown}", entries("M", "M")),
            (f"Δ, {shown}", entries("Delta", "Δ")), (f"AUC (şans 0,50), {shown}", of_auc)]


def _contrasts(version: str, versions: list) -> list:
    return [frozen._entry(f"{version}_{name}_s16f_minus_{other}", f"{of}(S-16F) - {of}({_ARM[other]})",
                          frozen._difference(_column(versions, "s16f", name), _column(versions, other, name)))
            for other in CONTRASTS for name, of in _MEASURES]


def _weights(versions: list) -> list:
    found = [p for v in versions for p in v.source_pairs if p.h >= 1]
    out = []
    for key, copier, shown in _GROUPS:
        weights = [p.weight for p in found if p.copier is copier]
        out += [_count(f"weight_{key}_number", f"{shown}: sayı", len(weights)),
                _count(f"weight_{key}_mean", f"{shown}: ortalama ağırlık", _mean(weights)),
                _count(f"weight_{key}_below_one", f"{shown}: ağırlığı 1'in altında olanların payı",
                       Fraction(sum(w < 1 for w in weights), len(weights)) if weights else None)]
    return out


def _steps(versions: list) -> list:
    out = []
    for name in _STEPPED:
        steps = [v.steps[name] for v in versions]
        out += [_count(f"{name}{_MEDIAN}", f"{_ARM[name]}: adım sayısının ortancası", _median(steps)),
                _count(f"{name}_steps_max", f"{_ARM[name]}: en büyük adım sayısı", max(steps, default=None)),
                _count(f"{name}_at_limit", f"{_ARM[name]}: adım sınırında duran çift sayısı",
                       sum(v.at_limit[name] for v in versions))]
    return out


def _degrees(versions: list) -> list:
    half = sum(any(d < Fraction(1, 2) for d in v.arms["s16f"].degrees.values()) for v in versions)
    differs = [v.second_differs for v in versions]
    return [_count("below_half", "S-16F: en az bir derecesi 1/2'nin altında olan çift sayısı", half),
            _count("below_low", "S-16F: zayıf bir sınıf üyeliğinin altında kalan derece sayısı",
                   sum(v.below_low for v in versions)),
            _count("second_differs", "S-16F: ikinci yolun dereceleri farklı sıraladığı çift sayısı",
                   None if None in differs else sum(differs))]


def build(results) -> dict:
    """{"pairs", "dropped", "sections": [(title, entries)], "ratios": entries}."""
    results = list(results)
    eligible = [r for r in results if r.eligible]
    if any(r.on.steps is None or r.on.source_pairs is None for r in eligible):
        raise ValueError("a result has no description of the learning: the tables take the results of `evaluate`")
    of = {version: [getattr(r, version) for r in eligible] for version, _ in _VERSIONS}
    on, off = of["on"], of["off"]
    ranged = {key: [v for v in on if _range(v.copy_sum) == key] for key, _ in RANGES}

    sections = []
    for version, shown in _VERSIONS:
        sections += _arm_sections(version, shown, of[version])
    sections += [(f"S-16F eksi öteki kestiriciler, {shown}", _contrasts(version, of[version]))
                 for version, shown in _VERSIONS]
    sections.append(("S-16F: kopyalı eksi kopyasız", [
        frozen._entry(f"on_minus_off_{name}_s16f", f"{of_name}, kopyalı eksi kopyasız",
                      frozen._difference(_column(on, "s16f", name), _column(off, "s16f", name)))
        for name, of_name in _MEASURES]))
    sections += [("S-16F: uyuşma ağırlıkları, kopyalı (en az bir uyuşması olan kaynak çiftleri)", _weights(on)),
                 ("Adımlar, kopyalı", _steps(on)),
                 ("S-16F dereceleri, kopyalı", _degrees(on)),
                 ("Kopyalama paylarının toplamına göre çift sayısı",
                  [_count(f"range_{key}_pairs", shown, len(ranged[key])) for key, shown in RANGES])]
    ratios = []
    for version, shown in _VERSIONS:
        ratios += _ratios(version, shown, of[version])
    for key, shown in RANGES:
        ratios += _ratios(f"range_{key}", f"kopyalı, {shown}", ranged[key])
    return {"pairs": len(eligible), "dropped": len(results) - len(eligible), "sections": sections, "ratios": ratios}


def _count_text(entry: dict) -> str:
    value = entry["value"]
    if value is None:
        return "tanımsız"
    if isinstance(value, int):
        return str(value)
    if entry["key"].endswith(_MEDIAN):
        return str(int(value)) if value == int(value) else f"{int(value)},5"
    return frozen._number(value)


def render(built: dict) -> str:
    lines = [HEADING,
             f"Uygun çift sayısı: {built['pairs']}. Uygun olmadığı için atılan çift sayısı: {built['dropped']}."]
    for title, entries in built["sections"]:
        lines += ["", title]
        lines += [f"  {e['label']}: {_count_text(e)}" if "value" in e else frozen._line(e) for e in entries]
    lines += ["", "Oranlar (çift çift oran hesaplanmaz)"]
    lines += [f"  {r['label']}: {frozen._number(r['ratio'])}" for r in built["ratios"]]
    return "\n".join(lines)


def as_json(built: dict) -> dict:
    """The frozen `as_json`. Exact means over 1,000 pairs can be longer than Python prints by default."""
    previous = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        return frozen.as_json(built)
    finally:
        sys.set_int_max_str_digits(previous)
