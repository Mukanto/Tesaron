"""Driver of the gate run of v0.9 (PREREG_v0.9, section 6). It needs the author's approval before a real run.

    python -B run_gate.py part  --pool POOL --experiments a:b --out DIR   # experiments a .. b-1 of one pool
    python -B run_gate.py merge --large FILE --out DIR                    # GATE.json, GATE.md

Pools: n1 and normal (0:500 each), one (0:1). `--large` is the file BUYUK_SINAMALAR.json of the large generator tests.
Every experiment is written to its own file at once; a complete record of the same code is skipped, a record of another
run is refused, so an interrupted run goes on by the same call.

`--trial N` of both commands is for tests: N pairs per experiment in the namespace `diagnostic` under the prefix
`v09-code6/`. Trial records and real ones are never merged.

Exit codes: 0 done (merge: the gate passes), 1 the gate fails, 2 refused, 3 stopped (two ways differ, a class fit is
unusable, the evaluation failed, or a code file was loaded that the records do not name).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

import locate  # noqa: E402  (finds the frozen repository and puts v07 and v08 on the path)

from araclar import kapi  # noqa: E402  (the frozen driver: records, files, exit codes)

from claims import values as claims_values  # noqa: E402
from evaluation import arms as evaluation_arms  # noqa: E402
from evaluation import pair as evaluation_pair  # noqa: E402

from gatetest import experiments, judge, pools, report  # noqa: E402
from worlds import spec3  # noqa: E402

RECORD_VERSION = 1
OK, FAILED, REFUSED, STOPPED = kapi.OK, kapi.FAILED, kapi.REFUSED, kapi.STOPPED
Refused, Stopped = kapi.Refused, kapi.Stopped
RESULT_JSON, RESULT_MD = "GATE.json", "GATE.md"
HERE = Path(__file__).resolve().parent  # v09
STOP_REASONS = (claims_values.WaysDiffer, claims_values.UnusableFit, claims_values.NotApplicable,
                claims_values.EvaluationFailed, evaluation_arms.WaysDiffer, evaluation_pair.WaysDiffer,
                evaluation_pair.UnusableFit)
clock = time.perf_counter


# ---------------------------------------------------------------------------------------------- what every record holds
def loaded_files() -> dict:
    """{name: path} of every code file of v09 (the tests excepted) and of the repository that is loaded now."""
    found = {}
    for module in list(sys.modules.values()):
        file = getattr(module, "__file__", None)
        if not file:
            continue
        path = Path(file).resolve()
        for root, prefix in ((HERE, "v09/"), (locate.REPOSITORY, "")):
            if path.is_relative_to(root):
                name = path.relative_to(root)
                if "tests" not in name.parts:
                    found[prefix + name.as_posix()] = path
                break
    return dict(sorted(found.items()))


CODE = loaded_files()  # everything a gate process loads is imported above


def code_hashes() -> dict:
    """{name: SHA-256} of `CODE` as the files are on disk."""
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in CODE.items()}


def versions() -> dict:
    return {**kapi.versions(), "record": RECORD_VERSION, "world_spec_3": spec3.VERSION, "gate_streams": pools.LABEL}


def setting(trial: bool) -> dict:
    return {"g": pools.G_SETTING, "J": pools.J_SETTING, **pools.place(trial)}


def header(trial: bool, n: int) -> dict:
    return {"kind": "record", "trial": trial, "N": n, "setting": setting(trial), "versions": versions(),
            "code_sha256": code_hashes()}


# ------------------------------------------------------------------------------------------------ part
def part(pool: str, first: int, last: int, out: Path, trial_n: int | None) -> int:
    if not 0 <= first < last <= pools.EXPERIMENTS[pool]:
        raise Refused(f"the pool {pool} has the experiments 0:{pools.EXPERIMENTS[pool]}")
    trial = trial_n is not None
    n = trial_n if trial else pools.N
    expected = header(trial, n)
    out.mkdir(parents=True, exist_ok=True)
    for number in range(first, last):
        path = out / kapi.record_name(pool, number)
        if kapi.is_done(path, expected, pool, number):
            print(f"{pool} {number}: there already", file=sys.stderr, flush=True)
            continue
        start = clock()
        try:  # a message of a stop reason holds no value
            record, by_step = claims_values._withholding(
                lambda: experiments.experiment(pool, number, n=n, **pools.place(trial)))
        except STOP_REASONS as error:
            raise Stopped(f"{pool} {number}: {type(error).__name__}: {error}") from None
        unnamed = sorted(set(loaded_files()) - set(CODE))
        if unnamed:
            raise Stopped(f"{pool} {number}: code was loaded that the record does not name: {', '.join(unnamed)}")
        record = {**expected, **record, "seconds": round(clock() - start, 3),
                  "seconds_by_step": {step: round(spent, 3) for step, spent in by_step.items()}}
        kapi.write_atomic(path, kapi._bytes(record))
        print(f"{pool} {number}: {record['eligible']} eligible, {record['dropped']} dropped, {record['seconds']} s",
              file=sys.stderr, flush=True)
        if record["slow_way_agrees"] is False:
            raise Stopped(f"{pool} {number}: the two ways differ")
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
    wanted = pools.N if trial_n is None else trial_n
    if first["N"] != wanted:
        raise Refused(f"the records have N = {first['N']}, not {wanted}")
    if first["versions"] != versions():
        raise Refused("the records have other versions")
    if first["code_sha256"] != code_hashes():
        raise Refused("the code differs from the code on disk now")


def read_large(path: Path) -> tuple:
    """(content, SHA-256) of the file of the large generator tests."""
    try:
        data = path.read_bytes()
        content = json.loads(data.decode("utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"the file of the large tests cannot be read: {type(error).__name__}") from error
    return content, hashlib.sha256(data).hexdigest()


def build_result(records: list, trial: bool, large: dict, large_sha256: str) -> dict:
    judged = judge.judge(records, large, judge.large_sizes())
    of_pools = {}
    for pool in pools.POOLS:
        of_pool = [r for r in records if r["pool"] == pool]
        steps = sorted({step for r in of_pool for step in r["seconds_by_step"]})
        of_pools[pool] = {
            "experiments": len(of_pool), "eligible": sum(r["eligible"] for r in of_pool),
            "dropped": sum(r["dropped"] for r in of_pool), "seconds": round(sum(r["seconds"] for r in of_pool), 3),
            "seconds_by_step": {s: round(sum(r["seconds_by_step"].get(s, 0.0) for r in of_pool), 3) for s in steps}}
    return {"kind": "gate", "trial": trial, **judged, "pools": of_pools, "large_sha256": large_sha256,
            **{key: records[0][key] for key in ("N", "setting", "versions", "code_sha256")}}


def merge(large_file: Path, out: Path, trial_n: int | None) -> int:
    trial = trial_n is not None
    records = read_records(out, trial)
    if not records:
        raise Refused("there is no record")
    check_run(records, trial_n)
    large, digest = read_large(large_file)
    result = build_result(records, trial, large, digest)
    kapi.write_atomic(out / RESULT_JSON, kapi._bytes(result))
    kapi.write_atomic(out / RESULT_MD, report.markdown(result).encode("utf-8"))
    failed = [f"{line['condition']} {line['kind']} {line['what']}" for line in result["lines"] if not line["ok"]]
    print(f"gate {'PASSED' if result['passed'] else 'FAILED'}" + "".join(f"\n  {name}" for name in failed))
    for condition, found in result["reported"]["raw_delta"].items():
        if found["to_author"]:
            print(f"{condition}: the mean of raw Delta lies beyond 0.0012: to the author before the freeze")
    return OK if result["passed"] else FAILED


# ------------------------------------------------------------------------------------------------ command line
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the gate run of v0.9")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("part")
    one.add_argument("--pool", choices=pools.POOLS, required=True)
    one.add_argument("--experiments", type=kapi._range, required=True, metavar="a:b")
    all_of = commands.add_parser("merge")
    all_of.add_argument("--large", type=Path, required=True, metavar="FILE")
    for command in (one, all_of):
        command.add_argument("--out", type=Path, required=True, metavar="DIR")
        command.add_argument("--trial", type=kapi._positive, metavar="N")
    args = parser.parse_args(argv)
    try:
        if args.command == "part":
            return part(args.pool, *args.experiments, args.out, args.trial)
        return merge(args.large, args.out, args.trial)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    except Stopped as error:
        print(f"stopped: {error}", file=sys.stderr)
        return STOPPED


if __name__ == "__main__":
    sys.exit(main())
