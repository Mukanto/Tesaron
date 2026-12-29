"""The commands of the study run: prepare, part, merge, repeat and rehearse, after `v08\\studyrun\\driver.py`.

A prepared folder holds PLAN.json, the records `kayit\\cift_NNNN.json`, the times `sure\\` and, after the merge,
RESULT.json, REPORT.txt and LISTING.json (folder and record names are those of the frozen `study`). The plan pins the
code of v07, v08 and v09, the frozen packages, the versions, the schedule and, in the study, the manifest and the result
of the gate; it holds no local path: files are named by their paths inside the repository. Every command compares the
plan whole with what is on disk.

The salt stands in PLAN.json and in no other file and no output; every message about the plan or the salt names files
and digests alone. Nothing but progress counts, paths and hashes is printed.

Every record is one file, written at once and never overwritten; times are in files of their own. A stop writes
DURDU.json and, beside it, DURDU.txt with the printed text of a run without a verdict (`finding.report.stopped`, the
reason and no value), and from then on every command refuses. A lack of memory, and a learning process that cannot be
started, do not stop: they interrupt the worker without a record, and the same call goes on later.

A folder that `repeat` works in is marked by REPETITION.json, which is not compared; `merge` refuses it, so that its
result files are written by `repeat` alone, which compares. A difference stops that folder (PREREG_v0.9, section 8).

While a record file is missing, `merge` (also inside `rehearse` and `repeat`) refuses and writes nothing, so that `part`
may go on and `merge` be called again; a doubled record is a stop, and so is a record that does not agree with itself.
`repeat` compares before it writes a result file.
"""

from __future__ import annotations

import contextlib
import json
import sys
from fractions import Fraction
from pathlib import Path

import locate  # noqa: F401  (the path to the frozen repository)

from evaluation import study  # noqa: E402
from evaluation import verdict as frozen_verdict  # noqa: E402

from finding import report, tables, verdict  # noqa: E402

from course import gatefile, learn_process, manifest, record, schedule  # noqa: E402
from course.manifest import kosu  # noqa: E402

__all__ = ["DIFFERS", "ERROR", "OK", "REFUSED", "STOPPED", "Refused", "Run", "merge", "outputs", "part", "prepare",
           "rehearse", "repeat"]

PLAN, RESULT, REPORT, LISTING = "PLAN.json", "RESULT.json", "REPORT.txt", "LISTING.json"
MARKER = "REPETITION.json"  # in a folder of `repeat`
STOP_TEXT = "DURDU.txt"
REHEARSAL_FIRST = ("PROVA: bu bir provadır, asıl koşu değildir; bütün kaynakları eşit güvenilirlikte, kopyalamalı "
                   "çiftlerle yapıldı, sayıları sonuç değildir.")
REHEARSAL_N1 = ("PROVA: kapıdan gelen N1 ortalama Δ değeri uydurmadır (kapı sonucu okunmaz); raporun N1 satırındaki "
                "sayılar ölçülmüş değildir.")
REHEARSAL_LAST = "PROVA"
REHEARSAL_N1_DELTA = (Fraction(1, 1000), 0.0001, 12345)  # made up
# the values whose intervals are written in RESULT.json
INTERVALS = ("g_s16f", "g_rho", "delta_s16f", "delta_rho", "c2", "c4", "c4_p")
OK, DIFFERS, REFUSED, STOPPED, ERROR = kosu.OK, kosu.DIFFERS, kosu.REFUSED, kosu.STOPPED, kosu.ERROR

Refused = study.Refused


@contextlib.contextmanager
def _long_integers():
    """Exact means over 1,000 pairs can be longer than Python prints by default."""
    previous = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        yield
    finally:
        sys.set_int_max_str_digits(previous)


# ------------------------------------------------------------------------------------------------ the plan
def _plan(mode: str, core: str, salt: str, **more) -> dict:
    try:
        seeds = schedule.pair_seeds(core, salt, schedule.N)
    except study.ScheduleError as error:
        raise Refused(str(error)) from None
    return {"mod": mode, "N": schedule.N, "g": study.G_SETTING, "J": study.J_SETTING, "core_sha256": core,
            "salt": salt, "seeds": [str(s) for s in seeds], "code_sha256": manifest.code_hashes(),
            "frozen_sha256": manifest.frozen_hashes(), "versions": kosu.versions(), **more}


def _verified_manifest() -> tuple:
    """(core, the manifest's part of the plan) of a manifest that matches what is on disk, in code folders without byte
    code."""
    manifest.check_inside_repository()
    if not manifest.path().is_file():
        raise Refused(f"no manifest: {manifest.NAME}")
    caches = manifest.byte_code()
    if caches:
        raise Refused(f"byte code lies in the code folders: {caches[0]}")
    data = manifest.path().read_bytes()
    found = manifest.differences(data)
    if found:
        more = f" and {len(found) - kosu.SHOWN} more" if len(found) > kosu.SHOWN else ""
        raise Refused(f"the manifest differs from what is on disk: {'; '.join(found[:kosu.SHOWN])}{more}")
    return (json.loads(data)["core_sha256"],
            {"manifest": manifest.NAME, "manifest_sha256": manifest.sha256(data), "gate": manifest.GATE,
             "gate_sha256": kosu._sha256(manifest.REPOSITORY / manifest.GATE)})


class Run:
    """A prepared folder whose plan is, whole, the one that would be made now from its mode, core and salt."""

    def __init__(self, out: Path):
        self.out = out
        if not (out / PLAN).is_file():
            raise Refused(f"not a prepared folder: {out}")
        if study.stopped(out):
            raise Refused(f"the run has stopped: {out / study.STOP}")
        data = (out / PLAN).read_bytes()
        try:
            plan = json.loads(data)
            mode, core, salt = plan["mod"], plan["core_sha256"], plan["salt"]
            code, frozen = dict(plan["code_sha256"]), dict(plan["frozen_sha256"])
        except (KeyError, TypeError, ValueError):
            raise Refused(f"the plan is malformed: {out / PLAN}") from None
        if mode not in (schedule.STUDY_MODE, schedule.REHEARSAL_MODE):
            raise Refused(f"the plan is malformed: {out / PLAN}")
        kosu.check_versions()
        kosu._check_same("the code", "the plan", manifest.code_hashes(), code)
        kosu._check_same("the frozen package", "the plan", manifest.frozen_hashes(), frozen)
        kosu.check_loaded_modules()
        self.rehearsal, more = mode == schedule.REHEARSAL_MODE, {}
        if self.rehearsal:
            if (core, salt) != (schedule.REHEARSAL_CORE, schedule.REHEARSAL_SALT):
                raise Refused("a rehearsal has the invented core and salt")
        else:
            found, more = _verified_manifest()
            if found != core:
                raise Refused("the manifest differs from that of the plan")
        expected = _plan(mode, core, salt, **more)
        if data != study.to_bytes(expected):
            names = ", ".join(kosu._differing(expected, plan)) or "its written form"
            raise Refused(f"the plan differs from the one of this run in: {names}")
        self.plan, self.seeds = expected, tuple(int(s) for s in expected["seeds"])
        self.header = {"mod": mode, "plan_sha256": manifest.sha256(data), "core_sha256": core,
                       "code_sha256": kosu.core_hash(expected["code_sha256"])}

    def stop(self, error: study.StudyStop) -> int:
        _write_stop(self.out, self.header["mod"], error)
        return kosu._stopped(self.out)


def _write_stop(out: Path, mode: str, error: study.StudyStop) -> None:
    """DURDU.json (the first reason stays) and the printed text of its reason."""
    study.write_stop(out, mode, error)
    reason = json.loads((out / study.STOP).read_text(encoding="utf-8"))["reason"]
    text = report.stopped(reason)
    if mode == schedule.REHEARSAL_MODE:
        text = f"{REHEARSAL_FIRST}\n\n{text}\n\n{REHEARSAL_LAST}"
    study.write_new(out / STOP_TEXT, (text + "\n").encode("utf-8"))


# ------------------------------------------------------------------------------------------------ prepare, part
def prepare(salt_file: Path, out: Path) -> int:
    kosu._new_folder(out)
    kosu.check_versions()
    kosu.check_loaded_modules()
    core, more = _verified_manifest()
    if not salt_file.is_file():  # the path is not named: a salt given in its place would be printed
        raise Refused("there is no salt file at the path given")
    plan = _plan(schedule.STUDY_MODE, core, kosu.read_salt(salt_file), **more)
    kosu._create(out, plan)
    print(f"{(out / PLAN).resolve()} {kosu._sha256(out / PLAN)}")
    return OK


def _is_done(path: Path, run: Run, index: int) -> bool:
    """Whether the record is there and agrees with itself. A file that is not whole is removed and computed again."""
    if not path.exists():
        return False
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        path.unlink()
        return False
    if not study.belongs(found, run.header, run.seeds) or found["index"] != index:
        raise Refused(f"not a record of this run: {path}")
    record.check_record(found, index)
    return True


def _one_pair(run: Run, index: int) -> int:
    """The record of pair `index`, computed if it is not there. STOPPED if the run stops."""
    path = run.out / study.RECORDS / study.record_name(index)
    try:
        ready = _is_done(path, run, index)
    except study.StudyStop as error:
        return run.stop(error)
    if not ready:
        try:
            content, seconds = record.compute_pair(index, run.seeds[index], rehearsal=run.rehearsal)
            data = study.to_bytes({**run.header, **content})
            if not study.write_new(path, data) and path.read_bytes() != data:
                raise study.StudyStop("a pair record is doubled with another content", index, "records")
        except study.StudyStop as error:
            return run.stop(error)
        study.write_new(run.out / study.TIMES / study.record_name(index),
                        study.to_bytes({"mod": run.header["mod"], "index": index, "seconds": seconds}))
    return OK


def _interrupted(what: str, index: int) -> int:
    print(f"interrupted: {what} at pair {index}", file=sys.stderr, flush=True)
    return ERROR


def part(out: Path, first: int, last: int) -> int:
    run = Run(out)
    if not 0 <= first < last <= schedule.N:
        raise Refused(f"a range lies within 0:{schedule.N}")
    for done, index in enumerate(range(first, last), start=1):
        if study.stopped(out):
            return kosu._stopped(out)
        try:
            code = _one_pair(run, index)
        except MemoryError:
            return _interrupted("out of memory", index)
        except learn_process.NotStarted:
            return _interrupted("the learning process could not be started", index)
        if code != OK:
            return code
        print(f"{done}/{last - first}", file=sys.stderr, flush=True)
    return OK


# ------------------------------------------------------------------------------------------------ merge
def _read_records(run: Run) -> list:
    """All records of a run in pair order. A foreign or unreadable file is refused; a missing, doubled or inconsistent
    record stops."""
    found, doubled = {}, []
    for path in sorted((run.out / study.RECORDS).glob("*")):
        if path.name.endswith(study.TEMPORARY_SUFFIX):
            continue
        try:
            one = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise Refused(f"unreadable record file: {path}") from None
        if not study.belongs(one, run.header, run.seeds):
            raise Refused(f"not a record of this run: {path}")
        index = one["index"]
        if path.name != study.record_name(index) or index in found:
            doubled.append(index)
        else:
            found[index] = one
    if doubled:
        raise study.StudyStop("a pair record is doubled", min(doubled), "records")
    missing = [i for i in range(len(run.seeds)) if i not in found]
    if missing:
        raise study.StudyStop("a pair record is missing", missing[0], "records")
    for i in range(len(run.seeds)):
        record.check_record(found[i], i)
    return [found[i] for i in range(len(run.seeds))]


def _verdict_values(arguments: dict) -> dict | None:
    """The exact values behind the printed text; None where the number of pairs allows no verdict."""
    try:
        found = verdict.decide(arguments["c2"], arguments["c4"])
        intervals = {name: frozen_verdict.interval(arguments[name]) for name in INTERVALS}
        for quantity in ("g", "delta"):
            for other in report.PARTS_OF_CLAIM:
                difference = [a - b for a, b in zip(arguments[f"{quantity}_s16f"], arguments[f"{quantity}_{other}"])]
                intervals[f"{quantity}_s16f_minus_{other}"] = frozen_verdict.interval(difference)
        bounds = {key: frozen_verdict.ratio_bound(arguments[x], arguments[y], verdict.ALPHA)
                  for key, x, y in (("G", "g_s16f", "g_rho"), ("Delta", "delta_s16f", "delta_rho"))}
    except verdict.NoVerdict:
        return None
    return {"C2": kosu._outcome(found.c2), "C4": kosu._outcome(found.c4), "holds": found.holds,
            "alpha": verdict.ALPHA,
            "intervals": {name: {"mean": str(i.mean), "lower": str(i.lower), "upper": str(i.upper)}
                          for name, i in intervals.items()},
            "ratio_bounds": {key: {"status": b.status, "value": None if b.value is None else str(Fraction(b.value)),
                                   "reason": b.reason} for key, b in bounds.items()}}


def outputs(plan: dict, records: list, n1_delta: tuple) -> tuple:
    """(RESULT.json, REPORT.txt) as bytes, from the complete records in any order and the values of N1 of the gate."""
    records = sorted(records, key=lambda one: one["index"])
    results = [record.rebuild(one) for one in records]
    built = tables.build(results)
    kosu._check_count(plan, records, built)
    arguments = report.report_arguments(results)
    rehearsal = plan["mod"] == schedule.REHEARSAL_MODE
    mean, error, count = n1_delta
    with _long_integers():
        text = f"{report.report(**arguments, n1_delta=n1_delta)}\n\n{tables.render(built)}"
        if rehearsal:
            text = f"{REHEARSAL_FIRST}\n{REHEARSAL_N1}\n\n{text}\n\n{REHEARSAL_LAST}"
        result = {"mod": plan["mod"], "plan_sha256": manifest.sha256(study.to_bytes(plan)),
                  "plan": {key: plan[key] for key in plan if key not in ("salt", "seeds")},
                  "n1_delta": {"mean": str(mean), "se": error, "n": count, "made_up": rehearsal},
                  "verdict": _verdict_values(arguments), "tables": tables.as_json(built), "pairs": records}
        return study.to_bytes(result), (text + "\n").encode("utf-8")


def _n1_delta(run: Run) -> tuple:
    """The values of N1: made up in a rehearsal, otherwise those of the result of the gate that the plan names."""
    if run.rehearsal:
        return REHEARSAL_N1_DELTA
    data = (manifest.REPOSITORY / manifest.GATE).read_bytes()
    if manifest.sha256(data) != run.plan["gate_sha256"]:
        raise Refused(f"the result of the gate is not the one of the plan: {manifest.GATE}")
    try:
        return gatefile.n1_delta(data)
    except gatefile.GateFileError as error:
        raise Refused(str(error)) from None


def _listing(run: Run) -> bytes:
    files = {p.relative_to(run.out).as_posix(): kosu._sha256(p) for p in sorted(run.out.rglob("*"))
             if p.is_file() and p.name != LISTING}
    return study.to_bytes({"mod": run.header["mod"], "files": files})


def _contents(out: Path) -> dict:
    """{relative name: bytes} of everything that a second computation must give again: no times, no listing."""
    paths_ = [out / PLAN, out / RESULT, out / REPORT,
              *(p for p in (out / study.RECORDS).glob("*") if not p.name.endswith(study.TEMPORARY_SUFFIX))]
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in paths_ if p.is_file()}


def _differences(first: Path, out: Path, result: bytes, text: bytes) -> list:
    """What this computation does not give again of the folder `first`; its two result files are not written yet."""
    ours, theirs = _contents(first), {**_contents(out), RESULT: result, REPORT: text}
    return sorted(name for name in set(ours) | set(theirs) if ours.get(name) != theirs.get(name))


def _merge(run: Run, first: Path | None = None) -> int:
    """Writes the result files; with `first` only if plan, records, result and report are those of that folder."""
    kosu._check_complete(run)
    n1 = _n1_delta(run)
    try:
        records = _read_records(run)
    except study.StudyStop as error:
        return run.stop(error)
    result, text = outputs(run.plan, records, n1)
    if first is not None:
        differing = _differences(first, run.out, result, text)
        if differing:
            print("differs:\n" + "\n".join(str(run.out / name) for name in differing))
            run.stop(study.StudyStop("the repetition differs from the first computation", step="repetition"))
            return DIFFERS
    kosu.check_loaded_modules()
    if study.stopped(run.out):  # another process may have stopped the run since the records were read
        return kosu._stopped(run.out)
    kosu._write(run.out / RESULT, result)
    kosu._write(run.out / REPORT, text)
    kosu._write(run.out / LISTING, _listing(run))
    return kosu._stopped(run.out) if study.stopped(run.out) else OK


def _announce(out: Path) -> None:
    print(f"{(out / LISTING).resolve()} {kosu._sha256(out / LISTING)}")


def merge(out: Path) -> int:
    run = Run(out)
    if (out / MARKER).is_file():
        raise Refused(f"the folder is a repetition: call `repeat`, which compares: {out}")
    code = _merge(run)
    if code == OK:
        _announce(out)
    return code


# ------------------------------------------------------------------------------------------------ repeat, rehearse
def repeat(out: Path, new: Path, prepare_only: bool = False) -> int:
    """Everything again in `new`, compared byte for byte. With `prepare_only` the folder is only made, so that `part`
    calls may share the work; the call without it computes what is left and compares."""
    first = Run(out)
    if not all((out / name).is_file() for name in (RESULT, REPORT, LISTING)):
        raise Refused(f"there is no result to repeat: {out}")
    if new.resolve() == out.resolve() or out.resolve() in new.resolve().parents:
        raise Refused("the new folder must lie outside the first")
    if new.exists():  # an interrupted or shared repetition goes on
        if not (new / PLAN).is_file() or (new / PLAN).read_bytes() != (out / PLAN).read_bytes():
            raise Refused(f"the folder exists and is not a repetition of this run: {new}")
        if (new / RESULT).exists():
            raise Refused(f"the folder holds a result already: {new}")
    else:
        kosu._new_folder(new)
        kosu._create(new, first.plan)
    kosu._write(new / MARKER, study.to_bytes({key: first.header[key] for key in ("mod", "plan_sha256")}))
    if prepare_only:
        print(f"{(new / PLAN).resolve()} {kosu._sha256(new / PLAN)}")
        return OK
    code = part(new, 0, schedule.N)
    if code != OK:
        return code
    code = _merge(Run(new), first=out)
    if code != OK:
        return code
    _announce(new)
    return OK


def rehearse(out: Path) -> int:
    kosu._new_folder(out)
    kosu.check_versions()
    kosu.check_loaded_modules()
    kosu._create(out, _plan(schedule.REHEARSAL_MODE, schedule.REHEARSAL_CORE, schedule.REHEARSAL_SALT))
    code = part(out, 0, schedule.N)
    return code if code != OK else merge(out)
