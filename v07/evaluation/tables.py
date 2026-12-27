"""The descriptive tables of the study (design section 9) from the pair records. Nothing here carries a verdict.

A record is the JSON content of a pair (`evaluation.study`): fraction strings, `null` for an AUC that a pair does not
define. Every value is exact; the pairs are the eligible ones, in pair order. No ratio of a single pair is formed: the
only ratios are ratios of means.
"""

from __future__ import annotations

from fractions import Fraction

from evaluation import verdict

__all__ = ["PARTS", "as_json", "build", "ordered", "render", "report_arguments"]

AUC_ARMS = ("rules", "equal", "r")
PARTS = ("OC", "OR", "D", "OR_POS", "OR_NEG", "OR_SINGLE", "D_WEAK", "D_REST", "ALL")
_ARM = {"rules": "öğrenilen", "equal": "eşit", "r": "gerçek güvenilirlikler", "no_rules": "kuralsız",
        "no_class": "sınıf olgusuz", "count": "yalnız rapor sayısına dayalı dereceler"}
_PART = {"OC": "OC", "OR": "OR", "D": "D", "OR_POS": "OR olumlu", "OR_NEG": "OR olumsuz",
         "OR_SINGLE": "OR, aynı işaretle yalnız bir kaynağın bildirdiği ifadeler",
         "D_WEAK": "D, her türetiminde en az bir zayıf sınıf olgusu kullanılan ifadeler",
         "D_REST": "D, zayıf sınıf olgusu kullanılmadan da türetilebilen ifadeler",
         "ALL": "OC, OR ve D birlikte, her çift içinde toplu AUC"}
HEADING = "BETİMSEL TABLOLAR: buradaki hiçbir sayı hüküm taşımaz."
CHECKER = ("Tam özel denetçi ayrı bir kol değildir: derecelerin ikinci hesap yoludur ve kestiriciyle aynı dereceleri "
           "verir.")


def ordered(records) -> list:
    """The records in pair order: nothing that is built from them depends on the order they were read in."""
    return sorted(records, key=lambda record: record["index"])


def _eligible(records) -> list:
    return [r for r in ordered(records) if r["eligible"]]


def _column(records, *path) -> list:
    """The value at `path` of every eligible record, None kept."""
    out = []
    for value in _eligible(records):
        for key in path:
            value = value[key]
        out.append(None if value is None else Fraction(value))
    return out


def report_arguments(records) -> dict:
    """The keyword arguments of `verdict.report`."""
    return {"c2": _column(records, "C2"), "c4": _column(records, "C4"), "k": _column(records, "K"),
            "g_l": _column(records, "G", "rules"), "g_r": _column(records, "G", "r"),
            "delta_l": _column(records, "delta", "rules", "Delta"), "delta_r": _column(records, "delta", "r", "Delta"),
            "delta_or_l": _column(records, "delta", "rules", "delta_or"),
            "delta_d_l": _column(records, "delta", "rules", "delta_d"),
            "delta_or_r": _column(records, "delta", "r", "delta_or"),
            "delta_d_r": _column(records, "delta", "r", "delta_d"),
            "auc_or_pos_l": _column(records, "auc", "rules", "OR_POS"),
            "auc_or_neg_l": _column(records, "auc", "rules", "OR_NEG"),
            "auc_d_l": _column(records, "auc", "rules", "D"),
            "dropped": sum(not r["eligible"] for r in records)}


# ------------------------------------------------------------------------------------------------ the entries
def _defined(values: list) -> list:
    return [v for v in values if v is not None]


def _entry(key: str, label: str, values: list) -> dict:
    """Mean over the pairs where the quantity is defined; the interval only where all eligible pairs define it."""
    found = _defined(values)
    out = {"key": key, "label": label, "pairs": len(found), "of": len(values), "mean": None, "lower": None,
           "upper": None}
    if found:
        out["mean"] = sum(found, Fraction(0)) / len(found)
    if found and len(found) == len(values):
        try:
            interval = verdict.interval(found)
        except verdict.NoVerdict:
            return out
        out["lower"], out["upper"] = interval.lower, interval.upper
    return out


def _difference(first: list, second: list) -> list:
    return [a - b for a, b in zip(first, second, strict=True)]


def _ratio(key: str, label: str, numerator: list, denominator: list) -> dict:
    """The ratio of the two means; None if there is no pair or the mean below is zero."""
    above, below = sum(numerator, Fraction(0)), sum(denominator, Fraction(0))
    return {"key": key, "label": label, "ratio": above / below if below else None}


def build(records) -> dict:
    """{"pairs", "dropped", "sections": [(title, entries)], "ratios": entries}."""
    g = {arm: _column(records, "G", arm) for arm in ("rules", "r", "no_rules", "no_class", "count")}
    delta = {arm: _column(records, "delta", arm, "Delta") for arm in ("rules", "r")}
    m = {arm: _column(records, "M", arm) for arm in ("rules", "equal", "no_rules", "no_class", "count")}
    n = len(g["rules"])
    half = [Fraction(1, 2)] * n

    main = [_entry("G_rules", "G, öğrenilen", g["rules"]), _entry("G_r", "G, gerçek güvenilirlikler", g["r"]),
            _entry("Delta_rules", "Δ, öğrenilen", delta["rules"]),
            _entry("Delta_r", "Δ, gerçek güvenilirlikler", delta["r"])]
    of_m = [_entry("M_rules", "M, öğrenilen", m["rules"]),
            _entry("M_rules_minus_half", "M, öğrenilen - 0,50", _difference(m["rules"], half)),
            _entry("M_equal", "M, eşit", m["equal"]),
            _entry("M_rules_minus_equal", "M, öğrenilen - eşit", _difference(m["rules"], m["equal"]))]
    of_m += [_entry(f"M_{arm}", f"M, {_ARM[arm]}", m[arm]) for arm in ("count", "no_rules", "no_class")]
    of_g = [_entry("G_no_class", "G, sınıf olgusuz", g["no_class"]), _entry("G_no_rules", "G, kuralsız", g["no_rules"]),
            _entry("G_rules_minus_no_class", "G(öğrenilen) - G(sınıf olgusuz)",
                   _difference(g["rules"], g["no_class"])),
            _entry("G_no_class_minus_no_rules", "G(sınıf olgusuz) - G(kuralsız)",
                   _difference(g["no_class"], g["no_rules"])),
            _entry("G_count", f"G, {_ARM['count']}", g["count"])]
    of_auc = [_entry(f"AUC_{arm}_{part}", f"{_PART[part]}, {_ARM[arm]}", _column(records, "auc", arm, part))
              for arm in AUC_ARMS for part in PARTS]
    return {"pairs": n, "dropped": sum(not r["eligible"] for r in records),
            "sections": [("G ve Δ", main), ("M", of_m), ("G: kuralsız, sınıf olgusuz ve rapor sayısı", of_g),
                         ("AUC (şans 0,50)", of_auc)],
            "ratios": [_ratio("G", "G: ortalamaların oranı (öğrenilen / gerçek)", g["rules"], g["r"]),
                       _ratio("Delta", "Δ: ortalamaların oranı (öğrenilen / gerçek)", delta["rules"], delta["r"])]}


# ------------------------------------------------------------------------------------------------ text and JSON
def _number(value) -> str:
    """A decimal with a comma, six places, rounded from the exact value."""
    if value is None:
        return "tanımsız"
    scaled = round(value * 10 ** 6)
    whole, part = divmod(abs(scaled), 10 ** 6)
    return f"{'-' if scaled < 0 else ''}{whole},{part:06d}"


def _line(entry: dict) -> str:
    interval = ("aralık yok" if entry["lower"] is None
                else f"%95 aralık [{_number(entry['lower'])}; {_number(entry['upper'])}]")
    return (f"  {entry['label']}: ortalama {_number(entry['mean'])}, {interval}; "
            f"tanımlı çift {entry['pairs']} / {entry['of']}")


def render(built: dict) -> str:
    lines = [HEADING, CHECKER,
             f"Uygun çift sayısı: {built['pairs']}. Uygun olmadığı için atılan çift sayısı: {built['dropped']}."]
    for title, entries in built["sections"]:
        lines += ["", title] + [_line(entry) for entry in entries]
    lines += ["", "Oranlar (çift çift oran hesaplanmaz)"]
    lines += [f"  {r['label']}: {_number(r['ratio'])}" for r in built["ratios"]]
    return "\n".join(lines)


def as_json(built: dict) -> dict:
    def plain(entry):
        return {key: str(value) if isinstance(value, Fraction) else value for key, value in entry.items()}

    return {"pairs": built["pairs"], "dropped": built["dropped"],
            "sections": [{"title": title, "entries": [plain(e) for e in entries]}
                         for title, entries in built["sections"]],
            "ratios": [plain(r) for r in built["ratios"]]}
