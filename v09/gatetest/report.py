"""GATE.md: the result of the gate in Turkish, in the form of v0.8's report. It adds no number that GATE.json does not
hold."""

from __future__ import annotations

import locate  # noqa: F401

from araclar import kapi  # noqa: E402

from gatetest import pools

__all__ = ["markdown"]

_DECISION = kapi._DECISION
_WHAT = {("N1", "G"): "S-16F, ham G", ("N3", "G"): "rapor sayısı, ham G", ("N7", "C2"): "C2", ("N7", "C4"): "C4",
         ("T", "C2"): "C2", ("T", "C4"): "C4", ("N6", "C2"): "C2", ("N6", "C4"): "C4"}
_IDENTITY = {"T": "C2 = G(ρ)/2 ve C4 = Δ(ρ)/2", "N6": "G = −G(ρ)", "equal": "eşit derecelerle G = Δ = 0",
             "copying": "sabit derecelerle D iddiaları kopyalamalı ve kopyalamasız aynı",
             "s14rf": "S-14RF iki sürümde aynı", "weights_one": "bütün ağırlıklar 1 iken S-16F = S-14F"}
_EXAMPLE = {"weights": "ağırlıklar çalışıyor (207/280, 177/245, 13/21, 53/84)",
            "one_check": "her olgu tek denetimde: S-14F = S-14"}
_GROUP = {"identities": "özdeşlikler", "examples": "elle kurulan örnekler", "generator": "üretecin büyük sınamaları"}
_DIFFERENCE = {"s16f-s14rf": "S-16F − S-14RF", "s16f-s14f": "S-16F − S-14F",
               "s14f_off-s14f": "S-14F kopyalamasız − kopyalamalı"}
_METRIC = {"G": "G", "Delta": "Δ"}
_START = {"0.55": "0,55", "0.95": "0,95", "draw1": "rastgele 1", "draw2": "rastgele 2"}
_MARK = "**dondurmadan önce yazara**"


def _number(value, digits: int = 6) -> str:
    return "—" if value is None else f"{value:.{digits}f}".replace(".", ",")


def _row(line: dict) -> tuple:
    """(condition, line, wanted, found) of one binding line."""
    condition, kind, what = line["condition"], line["kind"], line["what"]
    group = _GROUP.get(condition, condition)
    if kind == "false_passes":
        found = f"{line['passes']} / {line['experiments']} (Wilson üst sınırı {kapi._number(line['wilson_ucb'])})"
        if line["no_verdict"]:
            found += f"; hükümsüz deney: {line['no_verdict']}"
        return group, f"{_WHAT[condition, what]}: yanlış geçme", f"en çok {line['limit']}", found
    if kind == "drift":
        if line["z"] is not None:
            found = f"ortalama / standart hata = {kapi._number(line['z'])} ({line['pairs']} değer)"
        else:
            found = "standart hata 0, ortalama 0" if line["ok"] else "standart hata 0, ortalama 0 değil ya da değer yok"
        return group, f"{_WHAT[condition, what]}: yan yatma", f"mutlak değeri en çok {line['limit']}", found
    if kind == "identity":
        return (group, f"özdeşlik: {_IDENTITY[what]}", "her çiftte tam",
                f"bozulan çift: {line['broken']} / {line['checked']} (beklenen {line['wanted']})")
    if kind == "required":
        return group, _WHAT[condition, what], _DECISION[line["wanted"]], _DECISION[line["found"]]
    if kind == "example":
        return group, _EXAMPLE[what], "tutar", "tuttu" if line["ok"] else "tutmadı ya da yok"
    if kind == "two_ways":
        same = "aynı" if line["ok"] else "AYRI ya da yok"
        return f"havuz {condition}", "ilk iki çiftte iki yol", "aynı değerler", same
    found = "geçti" if line["ok"] else "; ".join(line["problems"])
    return group, "BUYUK_SINAMALAR.json", "on bir kalem geçti, boyutlar ve worlds dosyaları aynı", found


def _statistic(found: dict) -> str:
    return f"{_number(found['mean_value'])} ± {_number(found['se'])} ({found['n']} değer)"


def _reported(found: dict) -> list:
    lines = ["## Bildirilen satırlar (bağlayıcı değildir)", "",
             "Ortalama ± standart hata. Bu satırların hiçbiri kapının hükmünü değiştirmez.", "",
             "| Ne | Bulunan | Not |", "|---|---|---|"]
    for condition, label in (("N1", "N1: S-16F, ham Δ"), ("N3", "N3: ham Δ")):
        of = found["raw_delta"][condition]
        lines.append(f"| {label} | {_statistic(of)} | {_MARK if of['to_author'] else '±0,0012 içinde'} |")
    joint = found["n7_joint"]
    note = f"hükümsüz deney: {joint['no_verdict']}" if joint["no_verdict"] else ""
    lines.append(f"| N7: C2 ve C4 birlikte geçen deney | {joint['passes']} / {joint['experiments']} | {note} |")
    for column, of in found["differences"].items():
        name, metric = column.split(":")
        lines.append(f"| {_DIFFERENCE[name]}, {_METRIC[metric]} | {_statistic(of)} | |")
    for where, of in found["limits"].items():
        lines.append(f"| {where}: adım sınırında biten S-16F / S-14RF | {of['s16f']} / {of['s14rf']} "
                     f"({of['pairs']} çift) | |")
    lines += ["", "### S-16F başka başlangıçlardan", "",
              "| Başlangıç | 10⁻⁶'dan çok oynayan çift | G değişimi | Δ değişimi | Adım sınırında (çapa / son) |",
              "|---|---|---|---|---|"]
    for name in pools.STARTS:
        of = found["start"][name]
        lines.append(f"| {_START[name]} | {of['moved']} / {of['pairs']} | {_statistic(of['G'])} | "
                     f"{_statistic(of['Delta'])} | {of['at_limit']['anchor']} / {of['at_limit']['last']} |")
    return lines


def markdown(result: dict) -> str:
    title = "# DENEME — gerçek kapı değildir" if result["trial"] else "# Kapı sonucu (v0.9)"
    lines = [title, "", f"**{'KAPI GEÇTİ' if result['passed'] else 'KAPI KALDI'}**", "",
             f"Ayar g = {result['setting']['g']}, J = {result['setting']['J']}; "
             f"deney başına N = {result['N']} çift.", "",
             "## Bağlayıcı satırlar", "",
             "| Koşul | Satır | Gereken | Bulunan | Sonuç |", "|---|---|---|---|---|"]
    for line in result["lines"]:
        lines.append("| " + " | ".join(_row(line)) + f" | {'geçti' if line['ok'] else '**kaldı**'} |")
    lines += [""] + _reported(result["reported"])
    lines += ["", "## Havuzlar", "",
              "| Havuz | Deney | Uygun çift | Atılan çift | Süre (s) |", "|---|---|---|---|---|"]
    for pool, p in result["pools"].items():
        lines.append(f"| {pool} | {p['experiments']} | {p['eligible']} | {p['dropped']} | {p['seconds']:.0f} |")
    return "\n".join(lines) + "\n"
