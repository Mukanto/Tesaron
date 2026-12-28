"""The descriptive tables of v0.8 from the results of the pairs. Nothing here carries a verdict.

The input is one `values.Result` per proposed pair, as `values.evaluate` returns it. Every value is exact; the pairs are
the eligible ones; no ratio of a single pair is formed: the only ratios are ratios of means. The entries, the intervals,
the ratios, the heading and `as_json` are those of the frozen `evaluation.tables`.
"""

from __future__ import annotations

from fractions import Fraction

import paths  # noqa: F401  (the path to the frozen repository)

from evaluation import tables as frozen  # noqa: E402

from claims.values import ARMS  # noqa: E402

__all__ = ["ARMS", "ESTIMATORS", "HEADING", "as_json", "build", "render"]

ESTIMATORS = ("s12", "s13", "s14")
HEADING = frozen.HEADING
as_json = frozen.as_json
_ARM = {"s13": "S-13 (basit sayım)", "s14": "S-14 (tartan kestirici)", "r": "gerçek güvenilirlikler",
        "s12": "S-12 (v0.7 kestiricisi)", "count": "yalnız rapor sayısına dayalı dereceler", "equal": "eşit"}


def _count(key: str, label: str, value) -> dict:
    return {"key": key, "label": label, "value": value}


def _median(values: list):
    """The median of integers, a Fraction; None without a value."""
    if not values:
        return None
    ordered = sorted(values)
    return Fraction(ordered[(len(ordered) - 1) // 2] + ordered[len(ordered) // 2], 2)


def build(results) -> dict:
    """{"pairs", "dropped", "sections": [(title, entries)], "ratios": entries}."""
    results = list(results)
    eligible = [r for r in results if r.eligible]
    if any(r.steps is None or r.at_limit is None for r in eligible):
        raise ValueError("a result has no step count of S-14: the tables take the results of `evaluate`")

    def column(arm: str, name: str) -> list:
        if name in ("G", "M"):
            return [getattr(r.arms[arm], name) for r in eligible]
        return [r.arms[arm].delta[name] for r in eligible]

    def entries(name: str, shown: str) -> list:
        return [frozen._entry(f"{name}_{arm}", f"{shown}, {_ARM[arm]}", column(arm, name)) for arm in ARMS]

    of_auc = [frozen._entry(f"{name}_{arm}", f"{part}, {_ARM[arm]}", column(arm, name))
              for arm in ARMS for name, part in (("auc_or", "OR"), ("auc_d", "D"))]
    differences = [frozen._entry(f"{name}_s13_minus_s12", f"{shown}(S-13) - {shown}(S-12)",
                                 frozen._difference(column("s13", name), column("s12", name)))
                   for name, shown in (("G", "G"), ("Delta", "Δ"))]
    steps = [r.steps for r in eligible]
    of_steps = [_count("s14_steps_median", "Adım sayısının ortancası", _median(steps)),
                _count("s14_steps_max", "En büyük adım sayısı", max(steps, default=None)),
                _count("s14_at_limit", "Adım sınırında duran çift sayısı", sum(r.at_limit for r in eligible))]
    below = [_count(f"below_half_{arm}", _ARM[arm],
                    sum(any(d < Fraction(1, 2) for d in r.arms[arm].degrees.values()) for r in eligible))
             for arm in ESTIMATORS]
    ratios = [frozen._ratio(f"{name}_{arm}", f"{shown}: ortalamaların oranı ({_ARM[arm]} / gerçek)",
                            column(arm, name), column("r", name))
              for arm in ESTIMATORS for name, shown in (("G", "G"), ("Delta", "Δ"))]
    return {"pairs": len(eligible), "dropped": len(results) - len(eligible),
            "sections": [("G", entries("G", "G")), ("M", entries("M", "M")), ("Δ", entries("Delta", "Δ")),
                         ("AUC (şans 0,50)", of_auc), ("S-13 - S-12", differences),
                         ("S-14: adımlar", of_steps), ("En az bir derecesi 1/2'nin altında olan çift sayısı", below)],
            "ratios": ratios}


def _count_text(value) -> str:
    if value is None:
        return "tanımsız"
    if value == int(value):
        return str(int(value))
    return f"{int(value)},5"  # a median of integers is an integer or a half


def render(built: dict) -> str:
    lines = [HEADING,
             f"Uygun çift sayısı: {built['pairs']}. Uygun olmadığı için atılan çift sayısı: {built['dropped']}."]
    for title, entries in built["sections"]:
        lines += ["", title]
        lines += [f"  {e['label']}: {_count_text(e['value'])}" if "value" in e else frozen._line(e) for e in entries]
    lines += ["", "Oranlar (çift çift oran hesaplanmaz)"]
    lines += [f"  {r['label']}: {frozen._number(r['ratio'])}" for r in built["ratios"]]
    return "\n".join(lines)
