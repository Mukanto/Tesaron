"""Driver of the gate run (design section 6). It needs the owner's approval before a real run.

    python -B araclar/kapi.py parca     --havuz POOL --deney a:b --cikti DIR   # experiments a .. b-1 of one pool
    python -B araclar/kapi.py birlestir --cikti DIR                            # KAPI.json, KAPI.md

Pools: normal, n1, n5 (0:500 each), b1, p1 (0:1 each). Every experiment is written to its own file at once; an existing
complete record is skipped, so an interrupted run goes on.

`--deneme N` of `parca` and `--deneme` of `birlestir` are for tests: N pairs per experiment in the namespace `diagnostic`
under the prefix `evaluation-part4/`.

Exit codes: 0 done (birlestir: the gate passes), 1 the gate fails, 2 refused, 3 stopped (two ways differ, or a class fit
is unusable).
"""

from __future__ import annotations

import argparse
import hashlib
import json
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

from worldgen import spec1, spec2  # noqa: E402

from evaluation import gate, pair  # noqa: E402

TRIAL_NAMESPACE, TRIAL_ROOT = "diagnostic", "evaluation-part4/"
RECORD_VERSION = 1
OK, FAILED, REFUSED, STOPPED = 0, 1, 2, 3
RESULT_JSON, RESULT_MD = "KAPI.json", "KAPI.md"
clock = time.perf_counter


class Refused(Exception):
    """The requested step may not run on what is in the output directory."""


class Stopped(Exception):
    """The run stops; no verdict follows."""


# ------------------------------------------------------------------------------------------------ what every record holds
def code_hashes() -> dict:
    """{file: SHA-256} of the two packages and of this driver as they are on disk."""
    files = [p for package in ("worldgen", "evaluation") for p in (ROOT / package).rglob("*")
             if p.is_file() and "__pycache__" not in p.parts]
    files.append(Path(__file__).resolve())
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def versions() -> dict:
    return {"record": RECORD_VERSION, "python": platform.python_version(), "numpy": numpy.__version__,
            "world_spec_1": spec1.VERSION, "world_spec_2": spec2.VERSION, "eval_streams": gate.EVAL_LABEL}


def place(trial: bool) -> dict:
    """The namespace and the root prefix of the pools."""
    return ({"namespace": TRIAL_NAMESPACE, "root": TRIAL_ROOT} if trial
            else {"namespace": gate.NAMESPACE, "root": ""})


def setting(trial: bool) -> dict:
    return {"g": gate.G_SETTING, "J": gate.J_SETTING, "p1_L": spec1.DEFAULT_L, "p1_J": spec1.DEFAULT_J, **place(trial)}


def header(trial: bool, n: int) -> dict:
    return {"tur": "kayit", "deneme": trial, "N": n, "setting": setting(trial), "versions": versions(),
            "code_sha256": code_hashes()}


def record_name(pool: str, number: int) -> str:
    return f"{pool}_deney_{number:04d}.json"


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
def is_done(path: Path, expected: dict, pool: str, number: int) -> bool:
    """Whether the record is already there. An unreadable file is computed again; a record of another run is refused."""
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        complete = isinstance(data, dict) and {"conditions", "eligible", "dropped", "seconds"} <= set(data)
    except ValueError:
        return False
    if not complete:
        return False
    other = [key for key, value in expected.items() if data.get(key) != value]
    if (data.get("pool"), data.get("experiment")) != (pool, number):
        other.append("pool or experiment")
    if other:
        raise Refused(f"{path.name} belongs to another run (differs in: {', '.join(other)})")
    return True


def parca(pool: str, first: int, last: int, out: Path, trial_n: int | None) -> int:
    if not 0 <= first < last <= gate.EXPERIMENTS[pool]:
        raise Refused(f"the pool {pool} has the experiments 0:{gate.EXPERIMENTS[pool]}")
    trial = trial_n is not None
    n = trial_n if trial else gate.N
    expected = header(trial, n)
    out.mkdir(parents=True, exist_ok=True)
    for number in range(first, last):
        path = out / record_name(pool, number)
        if is_done(path, expected, pool, number):
            print(f"{pool} {number}: there already", file=sys.stderr, flush=True)
            continue
        start = clock()
        try:
            record = gate.experiment(pool, number, n=n, **place(trial))
        except (pair.WaysDiffer, pair.UnusableFit) as error:
            raise Stopped(f"{pool} {number}: {type(error).__name__}: {error}") from None
        record = {**expected, **record, "seconds": round(clock() - start, 3)}
        write_atomic(path, _bytes(record))
        print(f"{pool} {number}: {record['eligible']} eligible, {record['dropped']} dropped, {record['seconds']} s",
              file=sys.stderr, flush=True)
        if record["slow_way_agrees"] is False:
            raise Stopped(f"{pool} {number}: the slow way differs from the fast way")
    return OK


# ------------------------------------------------------------------------------------------------ birlestir
def read_records(out: Path, trial: bool) -> list:
    """All records of the folder; anything else with the ending .json is refused."""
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
        try:
            name = record_name(data["pool"], data["experiment"])
        except (KeyError, TypeError, ValueError) as error:
            raise Refused(f"{path.name} is malformed: {error!r}") from error
        if path.name != name:
            raise Refused(f"{path.name} holds the record of {name}: a doubled or foreign file")
        records.append(data)
    return records


def check_run(records: list, trial: bool) -> None:
    """A complete set of the run that the code on disk would make."""
    try:
        gate.check_set(records)
    except gate.IncompleteSet as error:
        raise Refused(f"not a complete set: {error}") from None
    first = records[0]  # check_set: the others do not differ from it
    if first["setting"] != setting(trial):
        raise Refused("the records have another setting")
    if not trial and first["N"] != gate.N:
        raise Refused(f"the records have N = {first['N']}, not {gate.N}")
    if first["code_sha256"] != code_hashes():
        raise Refused("the code differs from the code on disk now")


def build_result(records: list, trial: bool) -> dict:
    judged = gate.judge(records)
    pools = {}
    for pool in gate.POOLS:
        of_pool = [r for r in records if r["pool"] == pool]
        pools[pool] = {"experiments": len(of_pool), "eligible": sum(r["eligible"] for r in of_pool),
                       "dropped": sum(r["dropped"] for r in of_pool),
                       "seconds": round(sum(r["seconds"] for r in of_pool), 3)}
    normal = [r["conditions"]["T"]["sums"] for r in records if r["pool"] == "normal"]
    sums = {name: str(sum((Fraction(s[name]) for s in normal), Fraction(0))) for name in ("G_r", "Delta_r")}
    first = sorted(records, key=lambda r: (gate.POOLS.index(r["pool"]), r["experiment"]))[0]
    return {"tur": "kapi", "deneme": trial, "passed": judged["passed"], "lines": judged["lines"], "pools": pools,
            "r_sums": {**sums, "pairs": pools["normal"]["eligible"]},
            **{key: first[key] for key in ("N", "setting", "versions", "code_sha256")}}


_WHAT = {"C2": "C2", "C4": "C4", "K": "K", "main": "ana iddia", "main_or_K": "ana iddia ya da K", "G": "ham G",
         "Delta": "ham Δ", "C4_mean_negative": "C4 ortalaması"}
_IDENTITY = {"N5": "güvenilirliklerin farklı olduğu dalda K = 0", "T": "C2 = G(r)/2 ve C4 = Δ(r)/2",
             "N6": "C2 = -(3/2)·G(r)", "B1": "sayım dereceleri ile r aynı G ve Δ"}
_DECISION = {True: "geçti", False: "kaldı", None: "hüküm yok"}


def _number(value: float) -> str:
    return f"{value:.4f}".replace(".", ",")


def _row(line: dict) -> tuple:
    """(condition, line, wanted, found) of one judged line, in Turkish."""
    condition, kind, what = line["condition"], line["kind"], line["what"]
    if kind == "false_passes":
        found = f"{line['passes']} / {line['experiments']} (Wilson üst sınırı {_number(line['wilson_ucb'])})"
        if line["no_verdict"]:
            found += f"; hükümsüz deney: {line['no_verdict']}"
        return condition, f"{_WHAT[what]}: yanlış geçme", f"en çok {line['limit']}", found
    if kind == "drift":
        if line["z"] is not None:
            found = f"ortalama / standart hata = {_number(line['z'])} ({line['pairs']} çift)"
        else:
            found = "standart hata 0, ortalama 0" if line["ok"] else "standart hata 0, ortalama 0 değil"
        return condition, f"{_WHAT[what]}: yan yatma", f"mutlak değeri en çok {line['limit']}", found
    if kind == "identity":
        return (condition, f"özdeşlik: {_IDENTITY[condition]}", "her çiftte tam",
                f"bozulan deney: {line['broken_experiments']} / {line['experiments']}")
    if kind == "required":
        if what == "C4_mean_negative":
            found = {True: "negatif", False: "negatif değil", None: "hüküm yok"}[line["found"]]
            return condition, f"{_WHAT[what]} (ilk deney)", "negatif", found
        return condition, f"{_WHAT[what]} (ilk deney)", _DECISION[line["wanted"]], _DECISION[line["found"]]
    return f"havuz {condition}", "ilk iki çiftte yavaş yol", "hızlı yolla aynı", "aynı" if line["ok"] else "AYRI ya da yok"


def markdown(result: dict) -> str:
    lines = ["# DENEME — gerçek kapı değildir" if result["deneme"] else "# Kapı sonucu (v0.7)", "",
             f"**{'KAPI GEÇTİ' if result['passed'] else 'KAPI KALDI'}**", "",
             f"Ayar g = {result['setting']['g']}, J = {result['setting']['J']}; deney başına N = {result['N']} çift.", "",
             "| Koşul | Satır | Gereken | Bulunan | Sonuç |", "|---|---|---|---|---|"]
    for line in result["lines"]:
        lines.append("| " + " | ".join(_row(line)) + f" | {'geçti' if line['ok'] else '**kaldı**'} |")
    lines += ["", "## Havuzlar", "", "| Havuz | Deney | Uygun çift | Atılan çift | Süre (s) |", "|---|---|---|---|---|"]
    for pool, p in result["pools"].items():
        lines.append(f"| {pool} | {p['experiments']} | {p['eligible']} | {p['dropped']} | {p['seconds']:.0f} |")
    pairs_of_r = result["r_sums"]["pairs"]
    if pairs_of_r:
        means = {name: _number(float(Fraction(result["r_sums"][name]) / pairs_of_r)) for name in ("G_r", "Delta_r")}
        lines += ["", f"Gerçek güvenilirlikler (normal havuz, {pairs_of_r} çift): ortalama G = {means['G_r']}, "
                      f"ortalama Δ = {means['Delta_r']}."]
    return "\n".join(lines) + "\n"


def birlestir(out: Path, trial: bool) -> int:
    records = read_records(out, trial)
    if not records:
        raise Refused("there is no record")
    check_run(records, trial)
    result = build_result(records, trial)
    write_atomic(out / RESULT_JSON, _bytes(result))
    write_atomic(out / RESULT_MD, markdown(result).encode("utf-8"))
    failed = [f"{line['condition']} {line['kind']} {line['what']}" for line in result["lines"] if not line["ok"]]
    print(f"gate {'PASSED' if result['passed'] else 'FAILED'}" + "".join(f"\n  {name}" for name in failed))
    return OK if result["passed"] else FAILED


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
    parser = argparse.ArgumentParser(description="the gate run (design section 6)")
    commands = parser.add_subparsers(dest="command", required=True)
    part = commands.add_parser("parca")
    part.add_argument("--havuz", choices=gate.POOLS, required=True)
    part.add_argument("--deney", type=_range, required=True, metavar="a:b")
    part.add_argument("--cikti", type=Path, required=True, metavar="DIR")
    part.add_argument("--deneme", type=_positive, metavar="N")
    merge = commands.add_parser("birlestir")
    merge.add_argument("--cikti", type=Path, required=True, metavar="DIR")
    merge.add_argument("--deneme", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "parca":
            return parca(args.havuz, *args.deney, args.cikti, args.deneme)
        return birlestir(args.cikti, args.deneme)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    except Stopped as error:
        print(f"stopped: {error}", file=sys.stderr)
        return STOPPED


if __name__ == "__main__":
    sys.exit(main())
