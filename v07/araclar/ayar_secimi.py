"""Driver of the label-free calibration run (S2 sections 5.3 to 5.5).

    python -B araclar/ayar_secimi.py parca   --g G --cikti DIR    # (G, 40), (G, 56), (G, 72), seeds 0..255, local oracle
    python -B araclar/ayar_secimi.py denetim --g G --cikti DIR    # seeds 0 and 1 of them, general method against oracle
    python -B araclar/ayar_secimi.py sec          --cikti DIR    # exact means and the selection rule of 5.5

`--deneme N` (a plain `--deneme` for `sec`) is for tests: N diagnostic worlds per candidate, no calibration world.
Exit codes: 0 done, 1 the general method differs from the oracle, 2 refused, 3 no candidate qualifies.

Only the system input of a world leaves `system_input_of`; scoring and audit data are never read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import re
import sys
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy  # noqa: E402

from worldgen import measures, spec2  # noqa: E402
from worldgen.streams import Streams  # noqa: E402

NAMES = measures.MEASURES + ("M7a", "M7b")  # M7a and M7b are supplementary: stored, without a target range
SEEDS = range(256)
CHECK_SEEDS = (0, 1)
TRIAL_PREFIX = "ayar-deneme/"
OK, DIFFERENT, REFUSED, NONE_QUALIFIES = 0, 1, 2, 3


class Refused(Exception):
    """The requested step may not run on what is in the output directory."""


def candidate_name(g: int, J: int) -> str:
    return f"aday_g{g}_J{J}.json"


def check_name(g: int) -> str:
    return f"denetim_g{g}.json"


def worldgen_hashes() -> dict:
    """{file: SHA-256} of the package `worldgen` as it is on disk."""
    root = Path(spec2.__file__).parent
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


# ------------------------------------------------------------------------------------------------ worlds and numbers
def system_input_of(g: int, J: int, seed: int, trial: bool):
    """The system input of one A world; the rest of the world is dropped here."""
    if trial:
        streams = Streams(spec2.VERSION, seed, "diagnostic", TRIAL_PREFIX)
        return spec2.generate_world(streams, "A", g, J, spec2.draw_reliabilities(streams)).system_input
    return spec2.generate_calibration_world(seed, g, J).system_input


def measured(system_input, method: str) -> dict:
    values = measures.label_free_measures(system_input, method=method)
    return {name: values[name] for name in NAMES}


def encode(value):
    """An int stays an int, a Fraction becomes "a/b"."""
    if type(value) is int:
        return value
    if type(value) is Fraction:
        return f"{value.numerator}/{value.denominator}"
    raise TypeError(f"not an exact number: {value!r}")


def decode(value):
    if type(value) is int:
        return value
    if type(value) is str and re.fullmatch(r"-?[0-9]+/[1-9][0-9]*", value):
        return Fraction(value)
    raise ValueError(f"not an exact number: {value!r}")


def summarize(values: list) -> dict:
    """Exact mean, minimum and maximum and the population standard deviation over the worlds."""
    mean = Fraction(sum(values), len(values))
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return {"mean": mean, "min": min(values), "max": max(values), "sd": math.sqrt(variance)}


def refuse_existing(paths) -> None:
    existing = [p.name for p in paths if p.exists()]
    if existing:
        raise Refused(f"will not overwrite: {', '.join(existing)}")


def write_new(path: Path, data: dict) -> None:
    with open(path, "x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------------------------------------ parca and denetim
def parca(g: int, out: Path, trial_n: int | None) -> int:
    paths = {J: out / candidate_name(g, J) for J in spec2.J_VALUES}
    refuse_existing(paths.values())
    out.mkdir(parents=True, exist_ok=True)
    trial = trial_n is not None
    seeds = range(trial_n) if trial else SEEDS
    hashes = worldgen_hashes()
    for J, path in paths.items():
        rows = []
        for seed in seeds:
            values = measured(system_input_of(g, J, seed, trial), "oracle")
            rows.append({"tohum": seed, "olculer": {name: encode(v) for name, v in values.items()}})
            if len(rows) % 64 == 0 or len(rows) == len(seeds):
                print(f"(g, J) = ({g}, {J}): {len(rows)}/{len(seeds)}", file=sys.stderr, flush=True)
        write_new(path, {"tur": "aday", "deneme": trial, "g": g, "J": J, "tohum_sayisi": len(seeds),
                         "worldgen_sha256": hashes, "tohumlar": rows})
    return OK


def denetim(g: int, out: Path, trial_n: int | None) -> int:
    path = out / check_name(g)
    refuse_existing([path])
    out.mkdir(parents=True, exist_ok=True)
    trial = trial_n is not None
    seeds = CHECK_SEEDS[:trial_n] if trial else CHECK_SEEDS
    hashes = worldgen_hashes()
    checked, differences = [], []
    for J, seed in [(J, seed) for J in spec2.J_VALUES for seed in seeds]:
        system_input = system_input_of(g, J, seed, trial)
        oracle = measured(system_input, "oracle")
        general = measured(system_input, "general")
        checked.append([J, seed])
        differences = [{"J": J, "tohum": seed, "olcu": name, "oracle": encode(oracle[name]),
                        "general": encode(general[name])} for name in NAMES if oracle[name] != general[name]]
        print(f"(g, J) = ({g}, {J}), seed {seed}: {len(differences)} differences", file=sys.stderr, flush=True)
        if differences:
            break  # no further work
    write_new(path, {"tur": "denetim", "deneme": trial, "g": g, "tohum_sayisi": trial_n if trial else len(SEEDS),
                     "worldgen_sha256": hashes, "denetlenen": checked, "temiz": not differences,
                     "farklar": differences})
    return DIFFERENT if differences else OK


# ------------------------------------------------------------------------------------------------ sec: reading
def read_part(path: Path, kind: str, trial: bool, hashes: dict) -> dict:
    if not path.is_file():
        raise Refused(f"missing file: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"unreadable file {path.name}: {error}") from error
    if not isinstance(data, dict) or data.get("tur") != kind:
        raise Refused(f"{path.name} is not a file of kind {kind!r}")
    if data.get("deneme") is not trial:
        raise Refused(f"{path.name}: trial and real files may not be mixed; trial files need --deneme")
    if data.get("worldgen_sha256") != hashes:
        raise Refused(f"{path.name}: the worldgen files differ from those on disk now")
    return data


def read_parts(out: Path, trial: bool, hashes: dict) -> tuple:
    """(worlds per candidate, {(g, J): {measure: values in seed order}}) of nine complete candidates with clean checks."""
    candidates = {(g, J): read_part(out / candidate_name(g, J), "aday", trial, hashes) for g, J in measures.GRID}
    checks = {g: read_part(out / check_name(g), "denetim", trial, hashes) for g in spec2.G_VALUES}
    counts = {data.get("tohum_sayisi") for data in [*candidates.values(), *checks.values()]}
    n = next(iter(counts))
    if len(counts) != 1 or type(n) is not int or n < 1 or (not trial and n != len(SEEDS)):
        raise Refused(f"wrong or differing numbers of worlds: {sorted(map(str, counts))}")

    tables = {}
    for (g, J), data in candidates.items():
        name = candidate_name(g, J)
        try:
            rows = sorted(data["tohumlar"], key=lambda row: row["tohum"])
            if (data["g"], data["J"]) != (g, J):
                raise Refused(f"{name} holds another candidate")
            if [row["tohum"] for row in rows] != list(range(n)):
                raise Refused(f"{name}: the seeds 0..{n - 1} are not complete and unique")
            if any(set(row["olculer"]) != set(NAMES) for row in rows):
                raise Refused(f"{name}: a seed does not hold exactly the measures {', '.join(NAMES)}")
            tables[g, J] = {m: [decode(row["olculer"][m]) for row in rows] for m in NAMES}
        except (KeyError, TypeError, ValueError) as error:
            raise Refused(f"{name} is malformed: {error!r}") from error

    for g, data in checks.items():
        expected = [[J, seed] for J in spec2.J_VALUES for seed in CHECK_SEEDS[:n]]
        if data.get("g") != g or data.get("temiz") is not True or data.get("farklar") != []:
            raise Refused(f"{check_name(g)} is not a clean check of g = {g}")
        if data.get("denetlenen") != expected:
            raise Refused(f"{check_name(g)} does not cover all candidates and check seeds")
    return n, tables


# ------------------------------------------------------------------------------------------------ sec: outputs
def exact_and_decimal(value) -> dict:
    return {"tam": encode(value), "ondalik": float(value)}


def parameter_table() -> dict:
    """S2 section 2.1."""
    n_sources, n_entities = spec2.N_SOURCES, spec2.N_ENTITIES
    return {
        "S": n_sources, "E": n_entities, "K_c": spec2.N_CLASSES, "K_r": spec2.N_RELATIONS,
        "H": n_entities * (n_entities - 1), "P": n_sources * (n_sources - 1) // 2,
        "g": list(spec2.G_VALUES), "J": list(spec2.J_VALUES), "T_c": "56g", "T_r": spec2.N_RELATION_TOPICS,
        "T_e": spec2.N_EXTRA_TOPICS, "p_T": "1/2", "p_f": "1/4", "b_h": "0.600+0.050h, h=0..7", "w": 20,
        "r_eq": "0.775", "f": 1, "p0,p1": [q[0] // 4 for q in spec2.PROTOTYPES_QUARTERS],
        "sigma": str(spec2.SIGMA_QUARTERS / 4), "m": spec2.ROWS_PER_ENTITY, "M": len(SEEDS), "N": 200,
        "z": "externally supplied, [0, 2^128)", "delta": list(spec2.OFFSETS),
    }


def build_result(n: int, tables: dict, trial: bool, hashes: dict) -> dict:
    summaries = {c: {m: summarize(values) for m, values in table.items()} for c, table in tables.items()}
    selection = measures.select_configuration({c: {m: s["mean"] for m, s in row.items()} for c, row in summaries.items()})
    candidates = []
    for g, J in measures.GRID:
        rows = {}
        for m, s in summaries[g, J].items():
            limits = measures.TARGET_RANGES.get(m)
            rows[m] = {
                "ortalama": exact_and_decimal(s["mean"]),
                "aralik": None if limits is None else [exact_and_decimal(v) for v in limits],
                "aralikta": None if limits is None else m not in selection.failures[g, J],
                "en_kucuk": exact_and_decimal(s["min"]),
                "en_buyuk": exact_and_decimal(s["max"]),
                "standart_sapma": s["sd"],
            }
        candidates.append({"g": g, "J": J, "rapor_sayisi": measures.report_total(g, J), "olculer": rows,
                           "karsilanmayan": list(selection.failures[g, J])})
    result = {"deneme": trial}
    if trial:
        result["etiket"] = "DENEME"
    result.update({
        "secilen": None if selection.chosen is None else {"g": selection.chosen[0], "J": selection.chosen[1]},
        "karar_demeti": None if selection.key is None else [encode(v) for v in selection.key],
        "karsilanmayanlar": {f"({g}, {J})": list(selection.failures[g, J]) for g, J in measures.GRID},
        "adaylar": candidates,
        "uretec_surumu": spec2.VERSION,
        "parametre_tablosu": parameter_table(),
        "kalibrasyon_akisi": {
            "ad_alani": "diagnostic" if trial else "calibration",
            "onek": TRIAL_PREFIX if trial else "G{g:02d}-J{J:02d}/",
            "tohumlar": f"0..{n - 1}", "dunya": "A",
        },
        "worldgen_sha256": hashes,
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "zaman": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    return result


def markdown(result: dict) -> str:
    def number(entry) -> str:
        return f"{entry['ondalik']:.4f}"

    def limits(row) -> str:
        return "—" if row["aralik"] is None else f"{row['aralik'][0]['ondalik']:g} – {row['aralik'][1]['ondalik']:g}"

    candidates = result["adaylar"]
    chosen = result["secilen"]
    n = result["kalibrasyon_akisi"]["tohumlar"]
    lines = ["# DENEME — ayar seçimi (gerçek kalibrasyon koşusu değildir)" if result["deneme"]
             else "# Ayar seçimi (S2 bölüm 5.3–5.5)", ""]
    if chosen is None:
        lines.append("**Hiçbir aday bütün hedef aralıklarına uymuyor. Hiçbir ayar önerilmiyor; kurulum durur.**")
    else:
        total = next(c["rapor_sayisi"] for c in candidates if (c["g"], c["J"]) == (chosen["g"], chosen["J"]))
        key = ", ".join(str(v) for v in result["karar_demeti"])
        lines.append(f"**Seçilen ayar:** g = {chosen['g']}, J = {chosen['J']} (rapor sayısı {total}). "
                     f"Karar demeti: ({key})")
    lines += ["", f"Üreteç {result['uretec_surumu']}, tohumlar {n}, Python {result['python']}, "
                  f"numpy {result['numpy']}, zaman {result['zaman']}.", "", "## Ortalamalar", ""]

    lines.append("| Ölçü | Hedef | " + " | ".join(f"({c['g']}, {c['J']})" for c in candidates) + " |")
    lines.append("|" + "---|" * (2 + len(candidates)))
    for m in NAMES:
        cells = [number(c["olculer"][m]["ortalama"]) + (" (dışında)" if c["olculer"][m]["aralikta"] is False else "")
                 for c in candidates]
        lines.append(f"| {m} | {limits(candidates[0]['olculer'][m])} | " + " | ".join(cells) + " |")
    lines.append("| Rapor sayısı | | " + " | ".join(str(c["rapor_sayisi"]) for c in candidates) + " |")
    verdicts = ["uymuyor" if c["karsilanmayan"] else
                "**seçilen**" if chosen == {"g": c["g"], "J": c["J"]} else "uyuyor" for c in candidates]
    lines.append("| Sonuç | | " + " | ".join(verdicts) + " |")

    lines += ["", "## Karşılanmayan ölçüler", ""]
    lines += [f"- {name}: {', '.join(failed) if failed else 'yok'}" for name, failed in result["karsilanmayanlar"].items()]

    lines += ["", "## Dünyalar üzerinde yayılım", "",
              "Standart sapma, dünyalar üzerindeki popülasyon standart sapmasıdır."]
    for c in candidates:
        lines += ["", f"### g = {c['g']}, J = {c['J']}", "",
                  "| Ölçü | Ortalama | En küçük | En büyük | Standart sapma | Hedef | Durum |", "|" + "---|" * 7]
        for m in NAMES:
            row = c["olculer"][m]
            state = {True: "içinde", False: "dışında", None: "—"}[row["aralikta"]]
            lines.append(f"| {m} | {number(row['ortalama'])} | {number(row['en_kucuk'])} | {number(row['en_buyuk'])} | "
                         f"{row['standart_sapma']:.4f} | {limits(row)} | {state} |")
    return "\n".join(lines) + "\n"


def sec(out: Path, trial: bool) -> int:
    hashes = worldgen_hashes()
    n, tables = read_parts(out, trial, hashes)
    result = build_result(n, tables, trial, hashes)
    (out / "SONUC.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                                    newline="\n")
    (out / "SONUC.md").write_text(markdown(result), encoding="utf-8", newline="\n")
    if result["secilen"] is None:
        print("no candidate qualifies; nothing is proposed", file=sys.stderr)
        return NONE_QUALIFIES
    return OK


# ------------------------------------------------------------------------------------------------ command line
def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("N must be at least 1")
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="label-free calibration run (S2 sections 5.3 to 5.5)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("parca", "denetim", "sec"):
        command = commands.add_parser(name)
        command.add_argument("--cikti", type=Path, required=True, metavar="DIR")
        if name == "sec":
            command.add_argument("--deneme", action="store_true")
        else:
            command.add_argument("--g", type=int, choices=spec2.G_VALUES, required=True)
            command.add_argument("--deneme", type=_positive, metavar="N")
    args = parser.parse_args(argv)
    try:
        if args.command == "sec":
            return sec(args.cikti, args.deneme)
        step = parca if args.command == "parca" else denetim
        return step(args.g, args.cikti, args.deneme)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    sys.exit(main())
