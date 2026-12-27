"""Driver of the sensitivity table with artificial degrees (design section 8, last paragraph).

    python -B araclar/duyarlilik.py parca     --deney a:b --cikti DIR   # experiments a .. b-1
    python -B araclar/duyarlilik.py birlestir --cikti DIR               # DUYARLILIK.json, DUYARLILIK.md

No degree is learned. With probability X the degrees of a pair are the true reliabilities r, otherwise r assigned to the
sources at random. A random assignment has expectation 0 for G and for Delta, so the expected share of r's value is X in
both, and the expected mean of C2 and of C4 is (X - 0.5) times the mean of r's value.

Per pair one integer u in 0..9999 and one order of the eight sources are drawn from two streams of their own.
`pair.evaluate_given_many` is called with the single vector "r reassigned by the order"; the values of r follow exactly
from its result. For the share X of the grid, held as an integer of 10,000, the pair counts as r if u < X, else as
reassigned; the same u serves every X. All pairs lie in the namespace `diagnostic` under the prefix `duyarlilik/`.

Every experiment is written to its own file at once; an existing complete record is skipped, so an interrupted run goes on.

`--deneme N` of `parca` and `--deneme` of `birlestir` are for tests: N pairs per experiment under `duyarlilik-test/`.

Exit codes: 0 done, 2 refused, 3 stopped (two ways differ, a class fit is unusable, or a draw failed).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import sys
import time
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy  # noqa: E402

from worldgen import serialize as ser  # noqa: E402
from worldgen import spec2  # noqa: E402
from worldgen.streams import DrawFailure, Streams  # noqa: E402

from evaluation import arms, gate, verdict  # noqa: E402
from evaluation import pair as pairs  # noqa: E402

LABEL = "TESARON-V07-DUYARLILIK"  # the version label of the two streams of this table
NAMESPACE = "diagnostic"
RUN_ROOT, TRIAL_ROOT = "duyarlilik/", "duyarlilik-test/"
SCALE = 10_000
GRID = (4000, 5000, 5500, 6000, 6500, 7000, 8000, 10000)  # X in units of 1 / SCALE
N = 1000  # pairs per experiment
EXPERIMENTS = 500
RECORD_VERSION = 1
Z_95 = 1.959963984540054  # two-sided 95%
OK, REFUSED, STOPPED = 0, 2, 3
RESULT_JSON, RESULT_MD = "DUYARLILIK.json", "DUYARLILIK.md"
SENTENCES = ("Tablo yapay derecelerle hesaplandı; öğrenilen dereceler hiçbir yerde kullanılmadı.",
             "Karışımda çiftler ya tam başarılı ya rastgeledir; öğrenilen derecelerin değişkenliği farklı olabilir, "
             "bu yüzden tablo bir güç vaadi değildir.")
clock = time.perf_counter


class Refused(Exception):
    """The requested step may not run on what is in the output directory."""


class Stopped(Exception):
    """The run stops; no table follows."""


# ------------------------------------------------------------------------------------------------ one pair
def draw(seed: int, *, root: str) -> tuple:
    """(u, order) of a pair seed: u uniform in 0 .. SCALE - 1, order uniform among the 8! orders, the identity included."""
    streams = Streams(LABEL, seed, NAMESPACE)
    u = streams.stream(f"{root}mix/u").uniform_below(SCALE)
    return u, tuple(streams.stream(f"{root}mix/order").shuffle(range(8)))


def reference_vector(made) -> arms.Degrees:
    """r of a generated pair by source name; `evaluate_given_many` checks that A, B and the pair carry the same."""
    return arms.of_reliability({ser.source_str(s): Fraction(v, 1000) for s, v in enumerate(made.reliabilities)})


def pair_observation(seed: int, *, root: str) -> tuple:
    """(u, Given): the values of r reassigned on pair `seed`."""
    made = gate.make_pair("normal", seed, namespace=NAMESPACE, root=root)
    u, order = draw(seed, root=root)
    vector = arms.reassigned(reference_vector(made), order)
    return u, pairs.evaluate_given_many(made, {"reassigned": vector})["reassigned"]


# ------------------------------------------------------------------------------------------------ the mixing
def counts_as_r(u: int, share: int) -> bool:
    return u < share


def reference_of(given) -> tuple:
    """(G_r, Delta_r), exact: C2 = G - G_r / 2 and C4 = Delta - Delta_r / 2 of the reassigned vector."""
    return 2 * (given.G - given.C2), 2 * (given.delta["Delta"] - given.C4)


def mixed_values(u: int, share: int, given) -> tuple:
    """(C2, C4) of a pair at the share X."""
    g_r, delta_r = reference_of(given)
    g, delta = (g_r, delta_r) if counts_as_r(u, share) else (given.G, given.delta["Delta"])
    return g - g_r / 2, delta - delta_r / 2


def eligible_observations(observations: list) -> list:
    """An ineligible pair is dropped, as in the study."""
    return [(u, given) for u, given in observations if given.eligible]


def _passed(values: list):
    """The decision of the chain's t-test; None where the number of pairs allows no verdict."""
    try:
        return verdict.test(values, verdict.MAIN_ALPHA).passed
    except verdict.NoVerdict:
        return None


def _sums(values: list) -> list:
    """[sum, sum of squares], exact."""
    return [str(sum(values, Fraction(0))), str(sum((v * v for v in values), Fraction(0)))]


def record_values(number: int, seeds, observations) -> dict:
    """The record of experiment `number` without what the driver adds (versions, hashes, setting, time)."""
    seeds, observations = list(seeds), list(observations)
    if len(seeds) != len(observations):
        raise ValueError("one observation per proposed pair")
    eligible = eligible_observations(observations)
    references = [reference_of(given) for _, given in eligible]
    shares = {}
    for share in GRID:
        values = [mixed_values(u, share, given) for u, given in eligible]
        c2, c4 = [v[0] for v in values], [v[1] for v in values]
        two, four = _passed(c2), _passed(c4)
        main = None if two is None or four is None else two and four
        shares[str(share)] = {"passes": {"C2": two, "C4": four, "main": main}, "C2": _sums(c2), "C4": _sums(c4)}
    return {"experiment": number, "seeds": [seeds[0], seeds[-1]], "eligible": len(eligible),
            "dropped": len(observations) - len(eligible),
            "reference": {"G_r": _sums([g for g, _ in references]), "Delta_r": _sums([d for _, d in references])},
            "shares": shares}


def experiment(number: int, *, root: str, n: int = N) -> dict:
    seeds = range(number * n, (number + 1) * n)
    return record_values(number, seeds, [pair_observation(seed, root=root) for seed in seeds])


# ------------------------------------------------------------------------------------------------ what every record holds
def code_hashes() -> dict:
    """{file: SHA-256} of the two packages and of this driver as they are on disk."""
    files = [p for package in ("worldgen", "evaluation") for p in (ROOT / package).rglob("*")
             if p.is_file() and "__pycache__" not in p.parts]
    files.append(Path(__file__).resolve())
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def versions() -> dict:
    return {"record": RECORD_VERSION, "python": platform.python_version(), "numpy": numpy.__version__,
            "world_spec_2": spec2.VERSION, "streams": LABEL}


def place(trial: bool) -> str:
    return TRIAL_ROOT if trial else RUN_ROOT


def setting(trial: bool) -> dict:
    return {"g": gate.G_SETTING, "J": gate.J_SETTING, "namespace": NAMESPACE, "root": place(trial),
            "grid": list(GRID), "scale": SCALE, "alpha": verdict.MAIN_ALPHA}


def header(trial: bool, n: int) -> dict:
    return {"tur": "kayit", "deneme": trial, "N": n, "setting": setting(trial), "versions": versions(),
            "code_sha256": code_hashes()}


def record_name(number: int) -> str:
    return f"deney_{number:04d}.json"


def _bytes(data: dict) -> bytes:
    return (json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def write_atomic(path: Path, data: bytes) -> None:
    """The file appears complete or not at all."""
    temporary = path.with_name(f"{path.name}.{os.getpid()}.yazim")
    with open(temporary, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


# ------------------------------------------------------------------------------------------------ parca
def is_done(path: Path, expected: dict, number: int) -> bool:
    """Whether the record is already there. An unreadable file is computed again; a record of another run is refused."""
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        complete = isinstance(data, dict) and {"eligible", "dropped", "reference", "shares", "seconds"} <= set(data)
    except ValueError:
        return False
    if not complete:
        return False
    other = [key for key, value in expected.items() if data.get(key) != value]
    if data.get("experiment") != number:
        other.append("experiment")
    if other:
        raise Refused(f"{path.name} belongs to another run (differs in: {', '.join(other)})")
    return True


def parca(first: int, last: int, out: Path, trial_n: int | None) -> int:
    if not 0 <= first < last <= EXPERIMENTS:
        raise Refused(f"the experiments are 0:{EXPERIMENTS}")
    trial = trial_n is not None
    n = trial_n if trial else N
    expected = header(trial, n)
    out.mkdir(parents=True, exist_ok=True)
    for number in range(first, last):
        path = out / record_name(number)
        if is_done(path, expected, number):
            print(f"{number}: there already", file=sys.stderr, flush=True)
            continue
        start = clock()
        try:
            record = experiment(number, root=place(trial), n=n)
        except (pairs.WaysDiffer, pairs.UnusableFit, DrawFailure) as error:
            raise Stopped(f"experiment {number}: {type(error).__name__}: {error}") from None
        record = {**expected, **record, "seconds": round(clock() - start, 3)}
        write_atomic(path, _bytes(record))
        print(f"{number}: {record['eligible']} eligible, {record['dropped']} dropped, {record['seconds']} s",
              file=sys.stderr, flush=True)
    return OK


# ------------------------------------------------------------------------------------------------ birlestir
def read_records(out: Path, trial: bool) -> list:
    """The complete set of records of the run that the code on disk would make; anything else is refused."""
    records = []
    for path in sorted(out.glob("*.json")):
        if path.name == RESULT_JSON:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise Refused(f"unreadable file {path.name}: {error}") from error
        if not isinstance(data, dict) or data.get("tur") != "kayit":
            raise Refused(f"{path.name} is not a record")
        if data.get("deneme") is not trial:
            raise Refused(f"{path.name}: trial and real records may not be mixed; trial records need --deneme")
        number = data.get("experiment")
        if type(number) is not int or not 0 <= number < EXPERIMENTS:
            raise Refused(f"{path.name}: foreign experiment")
        if path.name != record_name(number):
            raise Refused(f"{path.name} holds the record of {record_name(number)}: a doubled or foreign file")
        records.append(data)
    if not records:
        raise Refused("there is no record")
    # one file name per experiment: none can be doubled, only missing
    found = {r["experiment"] for r in records}
    missing = [e for e in range(EXPERIMENTS) if e not in found]
    if missing:
        raise Refused(f"missing experiments: {len(missing)}, the first is {missing[0]}")
    n = records[0].get("N") if trial else N
    expected = header(trial, n)
    for r in records:
        other = [key for key, value in expected.items() if r.get(key) != value]
        if other:
            raise Refused(f"{record_name(r['experiment'])} belongs to another run (differs in: {', '.join(other)})")
        number = r["experiment"]
        if (r.get("seeds") != [number * n, (number + 1) * n - 1]
                or r.get("eligible", 0) + r.get("dropped", 0) != n
                or not {"reference", "shares", "seconds"} <= set(r)):
            raise Refused(f"{record_name(number)} is malformed or does not hold the pairs of its number")
    return records


def wilson(passes: int, total: int) -> tuple:
    """The two-sided 95% Wilson interval of passes / total."""
    p, z2 = passes / total, Z_95 * Z_95
    middle = p + z2 / (2 * total)
    half = Z_95 * math.sqrt(p * (1 - p) / total + z2 / (4 * total * total))
    scale = 1 + z2 / total
    return max(0.0, (middle - half) / scale), min(1.0, (middle + half) / scale)


def _total(cells: list) -> tuple:
    """(sum, sum of squares) over the records' [sum, sum of squares]."""
    return tuple(sum((Fraction(c[i]) for c in cells), Fraction(0)) for i in (0, 1))


def _relative(cells: list, pairs_used: int, reference_mean: Fraction) -> dict:
    """Mean and sample standard deviation of a pair value, both divided by the mean of the reference."""
    total, squares = _total(cells)
    mean = total / pairs_used if pairs_used else None
    variance = (squares - total * total / pairs_used) / (pairs_used - 1) if pairs_used > 1 else None
    usable = bool(reference_mean)
    return {"sum": str(total), "squares": str(squares),
            "mean_over_reference": float(mean / reference_mean) if usable and mean is not None else None,
            "sd_over_reference": (math.sqrt(variance) / abs(float(reference_mean))
                                  if usable and variance is not None else None)}


def build_result(records: list, trial: bool) -> dict:
    records = sorted(records, key=lambda r: r["experiment"])
    used = sum(r["eligible"] for r in records)
    reference, means = {}, {}
    for name in ("G_r", "Delta_r"):
        total, squares = _total([r["reference"][name] for r in records])
        means[name] = total / used if used else Fraction(0)
        reference[name] = {"sum": str(total), "squares": str(squares), "mean": float(means[name]) if used else None}
    shares = {}
    for share in GRID:
        cells = [r["shares"][str(share)] for r in records]
        row = {}
        for claim in ("C2", "C4", "main"):
            passes = sum(c["passes"][claim] is True for c in cells)
            row[claim] = {"passes": passes, "percent": 100 * passes / len(cells),
                          "wilson95": list(wilson(passes, len(cells))),
                          "no_verdict": sum(c["passes"][claim] is None for c in cells)}
        row["values"] = {claim: _relative([c[claim] for c in cells], used, means[of])
                         for claim, of in (("C2", "G_r"), ("C4", "Delta_r"))}
        shares[str(share)] = row
    first = records[0]
    return {"tur": "duyarlilik", "deneme": trial, "experiments": len(records), "pairs": used,
            "dropped": sum(r["dropped"] for r in records), "seconds": round(sum(r["seconds"] for r in records), 3),
            "reference": reference, "shares": shares,
            **{key: first[key] for key in ("N", "setting", "versions", "code_sha256")}}


def _number(value, digits: int = 4) -> str:
    return "—" if value is None else f"{value:.{digits}f}".replace(".", ",")


def _passes_cell(cell: dict) -> str:
    low, high = (_number(100 * v, 1) for v in cell["wilson95"])
    return f"{cell['passes']} · %{_number(cell['percent'], 1)} [{low}; {high}]"


def markdown(result: dict) -> str:
    lines = ["# DENEME — gerçek tablo değildir" if result["deneme"] else "# Duyarlılık tablosu (yapay dereceler)", "",
             f"{result['experiments']} deney, deney başına {result['N']} önerilen çift. "
             f"Çift sayısı: {result['pairs']}; atılan çift: {result['dropped']}.",
             f"Gerçek güvenilirliklerin ortalamaları: G = {_number(result['reference']['G_r']['mean'])}, "
             f"Δ = {_number(result['reference']['Delta_r']['mean'])}.", "",
             "Geçen sütunları: deney sayısı · yüzde [iki yanlı %95 Wilson aralığı, yüzde olarak]. "
             "Ortalama ve standart sapma sütunları, C2 için G(r), C4 için Δ(r) ortalamasına bölünmüştür; "
             "ortalamanın beklenen değeri X − 0,5.", "",
             "| X | C2 geçen | C4 geçen | İkisi de (ana iddia) | C2 ortalama | C4 ortalama | C2 std. sapma "
             "| C4 std. sapma |",
             "|---|---|---|---|---|---|---|---|"]
    for share in GRID:
        row = result["shares"][str(share)]
        cells = [_number(share / SCALE, 2), *(_passes_cell(row[c]) for c in ("C2", "C4", "main"))]
        cells += [_number(row["values"][c][key]) for key in ("mean_over_reference", "sd_over_reference")
                  for c in ("C2", "C4")]
        lines.append("| " + " | ".join(cells) + " |")
    without = max(row["main"]["no_verdict"] for row in result["shares"].values())
    if without:
        lines += ["", f"Hüküm verilemeyen deney (X başına en çok): {without}; bunlar geçmiş sayılmadı."]
    lines += ["", " ".join(SENTENCES)]
    return "\n".join(lines) + "\n"


def birlestir(out: Path, trial: bool) -> int:
    result = build_result(read_records(out, trial), trial)
    write_atomic(out / RESULT_JSON, _bytes(result))
    write_atomic(out / RESULT_MD, markdown(result).encode("utf-8"))
    print(f"written: {RESULT_JSON}, {RESULT_MD}")
    return OK


# ------------------------------------------------------------------------------------------------ command line
def _range(text: str) -> tuple:
    first, separator, last = text.partition(":")
    if not separator or not first.isdigit() or not last.isdigit():
        raise argparse.ArgumentTypeError("a range is written a:b")
    return int(first), int(last)


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("N must be at least 1")
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the sensitivity table with artificial degrees")
    commands = parser.add_subparsers(dest="command", required=True)
    part = commands.add_parser("parca")
    part.add_argument("--deney", type=_range, required=True, metavar="a:b")
    part.add_argument("--cikti", type=Path, required=True, metavar="DIR")
    part.add_argument("--deneme", type=_positive, metavar="N")
    merge = commands.add_parser("birlestir")
    merge.add_argument("--cikti", type=Path, required=True, metavar="DIR")
    merge.add_argument("--deneme", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "parca":
            return parca(*args.deney, args.cikti, args.deneme)
        return birlestir(args.cikti, args.deneme)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    except Stopped as error:
        print(f"stopped: {error}", file=sys.stderr)
        return STOPPED


if __name__ == "__main__":
    sys.exit(main())
