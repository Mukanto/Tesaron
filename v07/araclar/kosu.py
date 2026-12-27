"""Driver of the one study run (design sections 3, 4, 8 and 9). A real run needs the freeze and the owner's approval.

    python -B araclar/kosu.py hazirla   --manifest M --salt FILE --cikti DIR   # checks, then DIR with the schedule
    python -B araclar/kosu.py parca     --cikti DIR --cift a:b                 # a worker: the pairs a .. b-1; resumes
    python -B araclar/kosu.py birlestir --cikti DIR                            # SONUC.json, RAPOR.txt, MANIFEST.json
    python -B araclar/kosu.py yinele    --cikti DIR --yeni DIR2                # everything again, compared byte for byte
    python -B araclar/kosu.py prova     --cikti DIR                            # the whole path on N1 pairs, no permit

The manifest is that of the permit (`evaluation.seal`). Here its field "files" must list every file of the code
(`worldgen`, `evaluation`, `second` and this file), and it must have a field "frozen" with exactly the `*.py` files of
the packages `audit` and `tesaron` of the frozen repository (`worldgen.adapter.FROZEN_REPOSITORY`) and their SHA-256.
The core of the schedule is the SHA-256 of the sorted lines "path:sha256" of both, the frozen paths with the prefix
"frozen/" (a field "core_sha256", if the manifest has one, must equal it). The salt file holds 64 lower-case hexadecimal
characters and at most one line end.

The plan pins code, frozen files, versions and schedule, in the study and in the rehearsal. Every command checks the plan
whole against what is on disk, and that the loaded modules of the frozen packages are those of the frozen repository.
The learning process of a pair is not checked itself: it has the environment of its worker and resolves its imports
along a part of the worker's path.

Every record is one file, written at once and never overwritten; times are in files of their own. A stop writes
DURDU.json, and from then on every command refuses. While a record file is missing, `birlestir` (also inside `prova` and
`yinele`) refuses and writes nothing, so that `parca` may go on and `birlestir` be called again; a doubled record is a
stop, and so is a record that does not agree with itself. `yinele` compares before it writes a result file.

Nothing but progress counts, paths and hashes is printed.

Exit codes: 0 done, 1 `yinele` found a difference, 2 refused, 3 stopped, 4 interrupted, or an error outside a pair (its
type alone).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy  # noqa: E402

from worldgen import adapter  # noqa: E402

from evaluation import seal, study, tables, verdict  # noqa: E402

PYTHON_VERSION, NUMPY_VERSION = "3.14.2", "2.4.1"
CODE_PACKAGES = ("worldgen", "evaluation", "second")
FROZEN_PACKAGES = ("audit", "tesaron")
SHOWN = 10  # names in one refusal
MIN_FREE_BYTES = 500_000_000
PLAN, RESULT_JSON, REPORT, LISTING = "PLAN.json", "SONUC.json", "RAPOR.txt", "MANIFEST.json"
REHEARSAL_CORE = hashlib.sha256(b"TESARON-V07-PROVA|core").hexdigest()  # invented test strings
REHEARSAL_SALT = hashlib.sha256(b"TESARON-V07-PROVA|salt").hexdigest()
REHEARSAL_FIRST = "PROVA: bu bir provadır, asıl koşu değildir; N1 çiftleriyle yapıldı, sayıları sonuç değildir."
REHEARSAL_LAST = "PROVA"
OK, DIFFERS, REFUSED, STOPPED, ERROR = 0, 1, 2, 3, 4

Refused = study.Refused


# ------------------------------------------------------------------------------------------------ what a run is made of
def code_files() -> list:
    files = [p for package in CODE_PACKAGES for p in (ROOT / package).rglob("*")
             if p.is_file() and "__pycache__" not in p.parts]
    return sorted([*files, Path(__file__).resolve()])


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_hashes() -> dict:
    """{file: SHA-256} of the code as it is on disk."""
    return {p.relative_to(ROOT).as_posix(): _sha256(p) for p in code_files()}


def frozen_hashes() -> dict:
    """{"audit/...": SHA-256} of every `*.py` file of the frozen packages as it is on disk."""
    root = Path(adapter.FROZEN_REPOSITORY)
    found = {}
    for package in FROZEN_PACKAGES:
        files = [p for p in (root / package).rglob("*.py") if p.is_file() and "__pycache__" not in p.parts]
        if not files:
            raise Refused(f"the frozen package is not there: {root / package}")
        found.update({p.relative_to(root).as_posix(): _sha256(p) for p in files})
    return dict(sorted(found.items()))


def check_loaded_modules() -> None:
    """Every loaded module of a frozen package is a source file (or a folder) inside that package's own folder of the
    frozen repository; another place inside the repository is elsewhere too."""
    root = Path(adapter.FROZEN_REPOSITORY).resolve()

    def inside(place: str, package: str, is_file: bool) -> bool:
        path = Path(place).resolve()
        return path.is_relative_to(root / package) and (not is_file or path.suffix == ".py")

    for name, module in sorted(list(sys.modules.items())):
        package = name.partition(".")[0]
        if package not in FROZEN_PACKAGES:
            continue
        file = getattr(module, "__file__", None)
        places = [file] if file else list(getattr(module, "__path__", ()))  # a package without `__init__.py`
        if not places or not all(inside(place, package, bool(file)) for place in places):
            raise Refused(f"a module of the frozen package is loaded from elsewhere: {name}")


def core_hash(files: dict, frozen: dict | None = None) -> str:
    """SHA-256 of the sorted "path:sha256" lines (`audit/freeze.py` of the frozen repository), the lines of `frozen`
    with the prefix "frozen/"."""
    lines = {**files, **{f"frozen/{path}": digest for path, digest in (frozen or {}).items()}}
    return hashlib.sha256("\n".join(f"{path}:{lines[path]}" for path in sorted(lines)).encode("utf-8")).hexdigest()


def _differing(first: dict, second: dict) -> list:
    """The names under which two mappings do not hold the same, as written."""
    return sorted(k for k in set(first) | set(second)
                  if k not in first or k not in second
                  or json.dumps(first[k], sort_keys=True) != json.dumps(second[k], sort_keys=True))


def _check_same(what: str, of: str, now: dict, then: dict) -> None:
    differing = _differing(now, then)
    if differing:
        more = f" and {len(differing) - SHOWN} more" if len(differing) > SHOWN else ""
        raise Refused(f"{what} differs from that of {of}: {', '.join(differing[:SHOWN])}{more}")


def versions() -> dict:
    return {"python": platform.python_version(), "numpy": numpy.__version__}


def check_versions() -> None:
    if versions() != {"python": PYTHON_VERSION, "numpy": NUMPY_VERSION}:
        raise Refused(f"the run needs Python {PYTHON_VERSION} and NumPy {NUMPY_VERSION}")


def permit_and_core(manifest_path: Path) -> tuple:
    """(permit, core) of a manifest that matches the code and the frozen packages and lists every file of both."""
    if not manifest_path.is_file():
        raise Refused(f"no manifest: {manifest_path}")
    try:
        permit = seal.verify_permit(manifest_path)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = manifest["files"]
        listed = {(ROOT / relative).resolve() for relative in files}
    except (seal.SealError, OSError, ValueError) as error:
        raise Refused(f"the permit is refused: {error}") from None
    for path in code_files():
        if path.resolve() not in listed:
            raise Refused(f"the manifest does not list {path.relative_to(ROOT).as_posix()}")
    frozen = manifest.get("frozen")
    if not isinstance(frozen, dict):
        raise Refused("the manifest has no field 'frozen'")
    _check_same("the frozen package", "the manifest", frozen_hashes(), frozen)
    core = core_hash(files, frozen)
    if manifest.get("core_sha256", core) != core:
        raise Refused("the core hash of the manifest is not that of its files")
    return permit, core


def read_salt(path: Path) -> str:
    if not path.is_file():
        raise Refused(f"no salt file: {path}")
    text = path.read_bytes().decode("ascii", errors="replace")
    for end in ("\r\n", "\n"):
        if text.endswith(end):
            return text[:-len(end)]
    return text


def _new_folder(out: Path) -> None:
    if out.exists():
        raise Refused(f"the folder exists already: {out}")
    parent = out.resolve().parent
    while not parent.exists():
        parent = parent.parent
    if shutil.disk_usage(parent).free < MIN_FREE_BYTES:
        raise Refused(f"less than {MIN_FREE_BYTES} bytes are free at {parent}")


def _write(path: Path, data: bytes) -> None:
    """A file of the run is written once; written again it must be the same."""
    if not study.write_new(path, data) and path.read_bytes() != data:
        raise Refused(f"the file is there with another content: {path}")


def _create(out: Path, plan: dict) -> None:
    (out / study.RECORDS).mkdir(parents=True)
    (out / study.TIMES).mkdir()
    _write(out / PLAN, study.to_bytes(plan))


def _plan(mode: str, core: str, salt: str, **more) -> dict:
    seeds = study.pair_seeds(core, salt, study.N)
    return {"mod": mode, "N": study.N, "g": study.G_SETTING, "J": study.J_SETTING, "core_sha256": core, "salt": salt,
            "seeds": [str(s) for s in seeds], "code_sha256": code_hashes(), "frozen_sha256": frozen_hashes(),
            "versions": versions(), **more}


# ------------------------------------------------------------------------------------------------ an existing folder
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
            manifest = None if mode == study.REHEARSAL_MODE else Path(plan["manifest"])
        except (KeyError, TypeError, ValueError):
            raise Refused(f"the plan is malformed: {out / PLAN}") from None
        if mode not in (study.STUDY_MODE, study.REHEARSAL_MODE):
            raise Refused(f"the plan is malformed: {out / PLAN}")
        check_versions()
        _check_same("the code", "the plan", code_hashes(), code)
        _check_same("the frozen package", "the plan", frozen_hashes(), frozen)
        check_loaded_modules()
        self.rehearsal, self.permit, more = mode == study.REHEARSAL_MODE, None, {}
        if self.rehearsal:
            if (core, salt) != (REHEARSAL_CORE, REHEARSAL_SALT):
                raise Refused("a rehearsal has the invented core and salt")
        else:
            self.permit, found = permit_and_core(manifest)
            if found != core:
                raise Refused("the manifest differs from that of the plan")
            more = {"manifest": str(manifest), "manifest_sha256": _sha256(manifest)}
        try:
            expected = _plan(mode, core, salt, **more)
        except study.ScheduleError as error:
            raise Refused(str(error)) from None
        if data != study.to_bytes(expected):
            names = ", ".join(_differing(expected, plan)) or "its written form"
            raise Refused(f"the plan differs from the one of this run in: {names}")
        self.plan, self.seeds = expected, tuple(int(s) for s in expected["seeds"])
        self.header = {"mod": mode, "kosu": hashlib.sha256(data).hexdigest(),
                       "code_sha256": core_hash(expected["code_sha256"])}

    def stop(self, error: study.StudyStop) -> int:
        study.write_stop(self.out, self.header["mod"], error)
        print(f"stopped: {self.out / study.STOP}", file=sys.stderr, flush=True)
        return STOPPED


# ------------------------------------------------------------------------------------------------ hazirla, parca
def hazirla(manifest: Path, salt_file: Path, out: Path) -> int:
    _new_folder(out)
    check_versions()
    check_loaded_modules()
    _, core = permit_and_core(manifest)
    try:
        plan = _plan(study.STUDY_MODE, core, read_salt(salt_file), manifest=str(manifest.resolve()),
                     manifest_sha256=_sha256(manifest))
    except study.ScheduleError as error:
        raise Refused(str(error)) from None
    _create(out, plan)
    print(f"{(out / PLAN).resolve()} {_sha256(out / PLAN)}")
    return OK


def _is_done(path: Path, run: Run, index: int) -> bool:
    """Whether the record is there and agrees with itself. A file that is not whole is removed and computed again."""
    if not path.exists():
        return False
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        path.unlink()
        return False
    if not study.belongs(record, run.header, run.seeds) or record["index"] != index:
        raise Refused(f"not a record of this run: {path}")
    study.check_record(record, index)
    return True


def parca(out: Path, first: int, last: int) -> int:
    run = Run(out)
    if not 0 <= first < last <= study.N:
        raise Refused(f"a range lies within 0:{study.N}")
    for done, index in enumerate(range(first, last), start=1):
        if study.stopped(out):
            print(f"stopped: {out / study.STOP}", file=sys.stderr, flush=True)
            return STOPPED
        path = out / study.RECORDS / study.record_name(index)
        try:
            done_already = _is_done(path, run, index)
        except study.StudyStop as error:
            return run.stop(error)
        if not done_already:
            try:
                content, seconds = study.compute_pair(index, run.seeds[index], rehearsal=run.rehearsal,
                                                      permit=run.permit)
                data = study.to_bytes({"tur": "cift", **run.header, **content})
                if not study.write_new(path, data) and path.read_bytes() != data:
                    raise study.StudyStop("a pair record is doubled with another content", index, "records")
            except study.StudyStop as error:
                return run.stop(error)
            study.write_new(out / study.TIMES / study.record_name(index),
                            study.to_bytes({"mod": run.header["mod"], "index": index, "seconds": seconds}))
        print(f"{done}/{last - first}", file=sys.stderr, flush=True)
    return OK


# ------------------------------------------------------------------------------------------------ birlestir
def _outcome(outcome) -> dict:
    return {"n": outcome.n, "alpha": outcome.alpha, "mean": str(outcome.mean), "variance": str(outcome.variance),
            "t": None if math.isnan(outcome.t) else outcome.t, "p": None if math.isnan(outcome.p) else outcome.p,
            "passed": outcome.passed}


def _verdict_values(arguments: dict) -> dict | None:
    """The exact values behind the printed text; None where the number of pairs allows no verdict."""
    c2, c4, k = arguments["c2"], arguments["c4"], arguments["k"]
    try:
        found = verdict.decide(c2, c4, k)
        of = {name: arguments[name] for name in ("g_l", "g_r", "delta_l", "delta_r")}
        of.update(g_0=[a - b for a, b in zip(arguments["g_l"], k)], c2=c2, c4=c4, k=k)
        intervals = {name: verdict.interval(values) for name, values in of.items()}
        bounds = {key: verdict.ratio_bound(arguments[x], arguments[y], verdict.MAIN_ALPHA)
                  for key, x, y in (("G", "g_l", "g_r"), ("Delta", "delta_l", "delta_r"))}
    except verdict.NoVerdict:
        return None
    return {"C2": _outcome(found.c2), "C4": _outcome(found.c4), "K": _outcome(found.k), "main": found.main,
            "k_alpha": found.k_alpha, "k_supported": found.k_supported,
            "intervals": {name: {"mean": str(i.mean), "lower": str(i.lower), "upper": str(i.upper)}
                          for name, i in intervals.items()},
            "ratio_bounds": {key: {"status": b.status, "value": None if b.value is None else str(b.value),
                                   "reason": b.reason} for key, b in bounds.items()}}


def _check_count(plan: dict, records: list, built: dict) -> None:
    if not built["pairs"] + built["dropped"] == plan["N"] == len(records):
        raise Refused("eligible and dropped pairs, the records and N of the plan do not agree")


def outputs(plan: dict, records: list) -> tuple:
    """(SONUC.json, RAPOR.txt) as bytes, from the complete records in any order."""
    records = tables.ordered(records)
    built = tables.build(records)
    _check_count(plan, records, built)
    arguments = tables.report_arguments(records)
    text = f"{verdict.report(**arguments)}\n\n{tables.render(built)}"
    if plan["mod"] == study.REHEARSAL_MODE:
        text = f"{REHEARSAL_FIRST}\n\n{text}\n\n{REHEARSAL_LAST}"
    result = {"mod": plan["mod"], "plan": {key: plan[key] for key in plan if key != "seeds"},
              "verdict": _verdict_values(arguments), "tables": tables.as_json(built), "pairs": records}
    return study.to_bytes(result), (text + "\n").encode("utf-8")


def _listing(run: Run) -> bytes:
    files = {p.relative_to(run.out).as_posix(): _sha256(p) for p in sorted(run.out.rglob("*"))
             if p.is_file() and p.name != LISTING}
    return study.to_bytes({"mod": run.header["mod"], "files": files})


def _check_complete(run: Run) -> None:
    """An early merge is refused, not stopped: a record file that is not there yet may still be computed."""
    folder = run.out / study.RECORDS
    missing = [i for i in range(len(run.seeds)) if not (folder / study.record_name(i)).is_file()]
    if missing:
        raise Refused(f"{len(missing)} pair records are missing, the first is {missing[0]}")


def _stopped(out: Path) -> int:
    print(f"stopped: {out / study.STOP}", file=sys.stderr, flush=True)
    return STOPPED


def _differences(first: Path, out: Path, result: bytes, report: bytes) -> list:
    """What this computation does not give again of the folder `first`; its two result files are not written yet."""
    ours, theirs = _contents(first), {**_contents(out), RESULT_JSON: result, REPORT: report}
    return sorted(name for name in set(ours) | set(theirs) if ours.get(name) != theirs.get(name))


def _merge(run: Run, first: Path | None = None) -> int:
    """Writes the result files; with `first` only if plan, records, SONUC and RAPOR are those of that folder."""
    _check_complete(run)
    try:
        records = study.read_records(run.out, run.header, run.seeds)
    except study.StudyStop as error:
        return run.stop(error)
    result, report = outputs(run.plan, records)
    if first is not None:
        differing = _differences(first, run.out, result, report)
        if differing:
            print("differs:\n" + "\n".join(str(run.out / name) for name in differing))
            return DIFFERS
    check_loaded_modules()
    if study.stopped(run.out):  # another process may have stopped the run since the records were read
        return _stopped(run.out)
    _write(run.out / RESULT_JSON, result)
    _write(run.out / REPORT, report)
    _write(run.out / LISTING, _listing(run))
    return _stopped(run.out) if study.stopped(run.out) else OK


def _announce(out: Path) -> None:
    print(f"{(out / LISTING).resolve()} {_sha256(out / LISTING)}")


def birlestir(out: Path) -> int:
    code = _merge(Run(out))
    if code == OK:
        _announce(out)
    return code


# ------------------------------------------------------------------------------------------------ yinele, prova
def _contents(out: Path) -> dict:
    """{relative name: bytes} of everything that a second computation must give again: no times, no listing."""
    paths = [out / PLAN, out / RESULT_JSON, out / REPORT,
             *(p for p in (out / study.RECORDS).glob("*") if not p.name.endswith(study.TEMPORARY_SUFFIX))]
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in paths if p.is_file()}


def yinele(out: Path, new: Path) -> int:
    first = Run(out)
    if not all((out / name).is_file() for name in (RESULT_JSON, REPORT, LISTING)):
        raise Refused(f"there is no result to repeat: {out}")
    if new.resolve() == out.resolve() or out.resolve() in new.resolve().parents:
        raise Refused("the new folder must lie outside the first")
    if new.exists():  # an interrupted repetition goes on
        if not (new / PLAN).is_file() or (new / PLAN).read_bytes() != (out / PLAN).read_bytes():
            raise Refused(f"the folder exists and is not a repetition of this run: {new}")
        if (new / RESULT_JSON).exists():
            raise Refused(f"the folder holds a result already: {new}")
    else:
        _new_folder(new)
        _create(new, first.plan)
    code = parca(new, 0, study.N)
    if code != OK:
        return code
    code = _merge(Run(new), first=out)
    if code != OK:
        return code
    _announce(new)
    return OK


def prova(out: Path) -> int:
    _new_folder(out)
    check_versions()
    check_loaded_modules()
    _create(out, _plan(study.REHEARSAL_MODE, REHEARSAL_CORE, REHEARSAL_SALT))
    code = parca(out, 0, study.N)
    return code if code != OK else birlestir(out)


# ------------------------------------------------------------------------------------------------ command line
def _range(text: str) -> tuple:
    first, separator, last = text.partition(":")
    if not separator or not first.isdigit() or not last.isdigit():
        raise argparse.ArgumentTypeError("a range is written a:b")
    return int(first), int(last)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="the study run")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("hazirla")
    prepare.add_argument("--manifest", type=Path, required=True, metavar="M")
    prepare.add_argument("--salt", type=Path, required=True, metavar="FILE")
    part = commands.add_parser("parca")
    part.add_argument("--cift", type=_range, required=True, metavar="a:b")
    merge = commands.add_parser("birlestir")
    again = commands.add_parser("yinele")
    again.add_argument("--yeni", type=Path, required=True, metavar="DIR2")
    rehearsal = commands.add_parser("prova")
    for command in (prepare, part, merge, again, rehearsal):
        command.add_argument("--cikti", type=Path, required=True, metavar="DIR")
    args = parser.parse_args(argv)
    try:
        if args.command == "hazirla":
            return hazirla(args.manifest, args.salt, args.cikti)
        if args.command == "parca":
            return parca(args.cikti, *args.cift)
        if args.command == "birlestir":
            return birlestir(args.cikti)
        if args.command == "yinele":
            return yinele(args.cikti, args.yeni)
        return prova(args.cikti)
    except KeyboardInterrupt:  # no stop: the run goes on with the same command
        print("interrupted", file=sys.stderr)
        return ERROR
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED
    except Exception as error:  # no message and no traceback: they could hold values
        print(f"error: {type(error).__name__}", file=sys.stderr)
        return ERROR


if __name__ == "__main__":
    sys.exit(main())
