"""Driver of the gate run of v0.8 (TASARIM_v0.8.md section 5). It needs the owner's approval before a real run.

    python -B run_gate.py part  --pool POOL --experiments a:b --out DIR   # experiments a .. b-1 of one pool
    python -B run_gate.py merge --out DIR                                 # GATE.json, GATE.md

Pools: n1 and twin (0:500 each), normal (0:1). Every experiment is written to its own file at once; a complete record of
the same code is skipped, a record of another run is refused, so an interrupted run goes on by the same call.

`--trial N` of both commands is for tests: N pairs per experiment in the namespace `diagnostic` under the prefix
`v08-code3/`. Trial records and real ones are never merged.

Exit codes: 0 done (merge: the gate passes), 1 the gate fails, 2 refused, 3 stopped (two ways differ, a class fit is
unusable, the second way of an estimator does not apply, or the evaluation failed).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True

import paths  # noqa: E402  (the path to the frozen repository)

from araclar import kapi  # noqa: E402  (the frozen driver: records, files, exit codes)

from claims import values  # noqa: E402

from gatecheck import experiments, judge, worlds  # noqa: E402

TRIAL_NAMESPACE, TRIAL_ROOT = "diagnostic", "v08-code3/"
RECORD_VERSION = 1
OK, FAILED, REFUSED, STOPPED = kapi.OK, kapi.FAILED, kapi.REFUSED, kapi.STOPPED
Refused, Stopped = kapi.Refused, kapi.Stopped
RESULT_JSON, RESULT_MD = "GATE.json", "GATE.md"
HERE = Path(__file__).resolve().parent  # v08
# the files of v08 whose code a gate process loads, and no others: a file the gate does not load may change after it
OWN_FILES = ("run_gate.py", "paths.py",
             "counting/__init__.py", "counting/checks.py", "counting/learn.py", "counting/plain.py",
             "counting/weighted.py",
             "claims/__init__.py", "claims/values.py", "claims/verdict.py",
             "gatecheck/__init__.py", "gatecheck/worlds.py", "gatecheck/experiments.py", "gatecheck/judge.py")
FROZEN_PACKAGES = ("v07/worldgen", "v07/evaluation", "audit", "tesaron")
FROZEN_FILES = ("v07/araclar/kapi.py",)
STOP_REASONS = (values.WaysDiffer, values.UnusableFit, values.NotApplicable,
                values.EvaluationFailed)
clock = time.perf_counter


# ---------------------------------------------------------------------------------------------- what every record holds
def _files(folder: Path) -> list:
    return [p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts]


def code_files() -> dict:
    """{name: path} of the code of a record: of v08 the files of `OWN_FILES`, of the repository the packages and
    files the gate uses."""
    found = {f"v08/{name}": HERE / name for name in OWN_FILES}
    used = [p for package in FROZEN_PACKAGES for p in _files(paths.REPOSITORY / package)]
    used += [paths.REPOSITORY / name for name in FROZEN_FILES]
    found.update((p.relative_to(paths.REPOSITORY).as_posix(), p) for p in used)
    return dict(sorted(found.items()))


def code_hashes() -> dict:
    """{name: SHA-256} of `code_files` as they are on disk."""
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in code_files().items()}


def versions() -> dict:
    return {**kapi.versions(), "record": RECORD_VERSION}


def place(trial: bool) -> dict:
    """The namespace and the root prefix of the pools."""
    return ({"namespace": TRIAL_NAMESPACE, "root": TRIAL_ROOT} if trial
            else {"namespace": worlds.NAMESPACE, "root": ""})


def setting(trial: bool) -> dict:
    return {"g": worlds.G_SETTING, "J": worlds.J_SETTING, **place(trial)}


def header(trial: bool, n: int) -> dict:
    return {"kind": "record", "trial": trial, "N": n, "setting": setting(trial), "versions": versions(),
            "code_sha256": code_hashes()}


# ------------------------------------------------------------------------------------------------ part
def part(pool: str, first: int, last: int, out: Path, trial_n: int | None) -> int:
    if not 0 <= first < last <= worlds.EXPERIMENTS[pool]:
        raise Refused(f"the pool {pool} has the experiments 0:{worlds.EXPERIMENTS[pool]}")
    trial = trial_n is not None
    n = trial_n if trial else worlds.N
    expected = header(trial, n)
    out.mkdir(parents=True, exist_ok=True)
    for number in range(first, last):
        path = out / kapi.record_name(pool, number)
        if kapi.is_done(path, expected, pool, number):
            print(f"{pool} {number}: there already", file=sys.stderr, flush=True)
            continue
        start = clock()
        try:
            record = experiments.experiment(pool, number, n=n, **place(trial))
        except STOP_REASONS as error:  # their messages hold no value
            raise Stopped(f"{pool} {number}: {type(error).__name__}: {error}") from None
        record = {**expected, **record, "seconds": round(clock() - start, 3)}
        kapi.write_atomic(path, kapi._bytes(record))
        print(f"{pool} {number}: {record['eligible']} eligible, {record['dropped']} dropped, {record['seconds']} s",
              file=sys.stderr, flush=True)
        if record["slow_way_agrees"] is False:
            raise Stopped(f"{pool} {number}: the slow way differs from the fast way")
    return OK


# ------------------------------------------------------------------------------------------------ merge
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
        if not isinstance(data, dict) or data.get("kind") != "record":
            raise Refused(f"{path.name} is not a record")
        if data.get("trial") is not trial:
            raise Refused(f"{path.name}: trial and real records may not be mixed; trial records need --trial")
        try:
            name = kapi.record_name(data["pool"], data["experiment"])
        except (KeyError, TypeError, ValueError) as error:
            raise Refused(f"{path.name} is malformed: {error!r}") from error
        if path.name != name:
            raise Refused(f"{path.name} holds the record of {name}: a doubled or foreign file")
        records.append(data)
    return records


def check_run(records: list, trial_n: int | None) -> None:
    """A complete set of the run that the code on disk would make."""
    try:
        judge.check_set(records)
    except judge.IncompleteSet as error:
        raise Refused(f"not a complete set: {error}") from None
    first = records[0]  # check_set: the others do not differ from it
    if first["setting"] != setting(trial_n is not None):
        raise Refused("the records have another setting")
    wanted = worlds.N if trial_n is None else trial_n
    if first["N"] != wanted:
        raise Refused(f"the records have N = {first['N']}, not {wanted}")
    if first["code_sha256"] != code_hashes():
        raise Refused("the code differs from the code on disk now")


def build_result(records: list, trial: bool) -> dict:
    judged = judge.judge(records)
    records = sorted(records, key=lambda r: (worlds.POOLS.index(r["pool"]), r["experiment"]))
    pools = {}
    for pool in worlds.POOLS:
        of_pool = [r for r in records if r["pool"] == pool]
        pools[pool] = {"experiments": len(of_pool), "eligible": sum(r["eligible"] for r in of_pool),
                       "dropped": sum(r["dropped"] for r in of_pool),
                       "seconds": round(sum(r["seconds"] for r in of_pool), 3),
                       "s14_estimates": sum(r["s14_estimates"] for r in of_pool),
                       "s14_at_limit": sum(r["s14_at_limit"] for r in of_pool),
                       "s14_max_steps": max((r["s14_max_steps"] for r in of_pool if r["s14_max_steps"] is not None),
                                            default=None)}
    normal = [r["conditions"]["T"]["sums"] for r in records if r["pool"] == "normal"]
    sums = {name: str(sum((Fraction(s[name]) for s in normal), Fraction(0))) for name in ("G_r", "Delta_r")}
    return {"kind": "gate", "trial": trial, "passed": judged["passed"], "lines": judged["lines"], "pools": pools,
            "r_sums": {**sums, "pairs": pools["normal"]["eligible"]},
            **{key: records[0][key] for key in ("N", "setting", "versions", "code_sha256")}}


_WHAT = {"N1": {"G_s13": "S-13, ham G", "Delta_s13": "S-13, ham Δ", "G_s14": "S-14, ham G",
                "Delta_s14": "S-14, ham Δ", "D2": "D2", "D4": "D4", "second": "ikinci iddia",
                "main_or_second": "ana ya da ikinci iddia"},
         "N8": {"G_s14": "S-14 ikiz farkı, G", "Delta_s14": "S-14 ikiz farkı, Δ",
                "both_s14": "S-14 ikiz farkı, G ve Δ birlikte", "G_s13": "S-13 ikiz farkı, G",
                "Delta_s13": "S-13 ikiz farkı, Δ", "both_s13": "S-13 ikiz farkı, G ve Δ birlikte"},
         "T": {"C2": "C2", "C4": "C4"},
         "N6": {"C2": "C2", "C4": "C4", "C4_mean_negative": "C4 ortalaması"},
         "P2": {"G": "S-13 − S-12, G", "Delta": "S-13 − S-12, Δ"}}
_IDENTITY = {"T": "C2 = G(r)/2 ve C4 = Δ(r)/2", "N6": "C2 = -(3/2)·G(r)"}


def _row(line: dict) -> tuple:
    """(condition, line, wanted, found) of one judged line, in Turkish."""
    condition, kind, what = line["condition"], line["kind"], line["what"]
    if kind == "false_passes":
        found = f"{line['passes']} / {line['experiments']} (Wilson üst sınırı {kapi._number(line['wilson_ucb'])})"
        if line["no_verdict"]:
            found += f"; hükümsüz deney: {line['no_verdict']}"
        return condition, f"{_WHAT[condition][what]}: yanlış geçme", f"en çok {line['limit']}", found
    if kind == "drift":
        if line["z"] is not None:
            found = f"ortalama / standart hata = {kapi._number(line['z'])} ({line['pairs']} çift)"
        else:
            found = "standart hata 0, ortalama 0" if line["ok"] else "standart hata 0, ortalama 0 değil"
        return condition, f"{_WHAT[condition][what]}: yan yatma", f"mutlak değeri en çok {line['limit']}", found
    if kind == "identity":
        return (condition, f"özdeşlik: {_IDENTITY[condition]}", "her çiftte tam",
                f"bozulan deney: {line['broken_experiments']} / {line['experiments']}")
    if kind == "required":
        if what == "C4_mean_negative":
            found = {True: "negatif", False: "negatif değil", None: "hüküm yok"}[line["found"]]
            return condition, f"{_WHAT[condition][what]} (ilk deney)", "negatif", found
        return (condition, f"{_WHAT[condition][what]} (ilk deney)", kapi._DECISION[line["wanted"]],
                kapi._DECISION[line["found"]])
    same = "aynı" if line["ok"] else "AYRI ya da yok"
    return f"havuz {condition}", "ilk iki çiftte yavaş yol", "hızlı yolla aynı", same


def markdown(result: dict) -> str:
    lines = ["# DENEME — gerçek kapı değildir" if result["trial"] else "# Kapı sonucu (v0.8)", "",
             f"**{'KAPI GEÇTİ' if result['passed'] else 'KAPI KALDI'}**", "",
             f"Ayar g = {result['setting']['g']}, J = {result['setting']['J']}; "
             f"deney başına N = {result['N']} çift.", "",
             "| Koşul | Satır | Gereken | Bulunan | Sonuç |", "|---|---|---|---|---|"]
    for line in result["lines"]:
        lines.append("| " + " | ".join(_row(line)) + f" | {'geçti' if line['ok'] else '**kaldı**'} |")
    lines += ["", "## Havuzlar", "",
              "| Havuz | Deney | Uygun çift | Atılan çift | Süre (s) |", "|---|---|---|---|---|"]
    for pool, p in result["pools"].items():
        lines.append(f"| {pool} | {p['experiments']} | {p['eligible']} | {p['dropped']} | {p['seconds']:.0f} |")
    lines += ["", "## S-14 adımları (koşul değildir)", "",
              "| Havuz | Tahmin | Adım sınırında biten | En çok adım |", "|---|---|---|---|"]
    for pool, p in result["pools"].items():
        most = "—" if p["s14_max_steps"] is None else p["s14_max_steps"]
        lines.append(f"| {pool} | {p['s14_estimates']} | {p['s14_at_limit']} | {most} |")
    pairs_of_r = result["r_sums"]["pairs"]
    if pairs_of_r:
        means = {name: kapi._number(float(Fraction(result["r_sums"][name]) / pairs_of_r))
                 for name in ("G_r", "Delta_r")}
        lines += ["", f"Gerçek güvenilirlikler (normal havuz, {pairs_of_r} çift): ortalama G = {means['G_r']}, "
                      f"ortalama Δ = {means['Delta_r']}."]
    return "\n".join(lines) + "\n"


def merge(out: Path, trial_n: int | None) -> int:
    trial = trial_n is not None
    records = read_records(out, trial)
    if not records:
        raise Refused("there is no record")
    check_run(records, trial_n)
    result = build_result(records, trial)
    kapi.write_atomic(out / RESULT_JSON, kapi._bytes(result))
    kapi.write_atomic(out / RESULT_MD, markdown(result).encode("utf-8"))
    failed = [f"{line['condition']} {line['kind']} {line['what']}" for line in result["lines"] if not line["ok"]]
    print(f"gate {'PASSED' if result['passed'] else 'FAILED'}" + "".join(f"\n  {name}" for name in failed))
    for pool, p in result["pools"].items():
        if p["s14_estimates"]:
            print(f"{pool}: {p['s14_at_limit']} of {p['s14_estimates']} S-14 estimates ended at the step limit, "
                  f"largest number of steps {p['s14_max_steps']}")
    return OK if result["passed"] else FAILED


# ------------------------------------------------------------------------------------------------ command line
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the gate run of v0.8")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("part")
    one.add_argument("--pool", choices=worlds.POOLS, required=True)
    one.add_argument("--experiments", type=kapi._range, required=True, metavar="a:b")
    all_of = commands.add_parser("merge")
    for command in (one, all_of):
        command.add_argument("--out", type=Path, required=True, metavar="DIR")
        command.add_argument("--trial", type=kapi._positive, metavar="N")
    args = parser.parse_args(argv)
    try:
        if args.command == "part":
            return part(args.pool, *args.experiments, args.out, args.trial)
        return merge(args.out, args.trial)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    except Stopped as error:
        print(f"stopped: {error}", file=sys.stderr)
        return STOPPED


if __name__ == "__main__":
    sys.exit(main())
