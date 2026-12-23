"""The driver of the synthetic end-to-end rehearsal (PREREG_v0.6 section 9, "Part 3c-2, C"; K3 and the timing rule of section 6.1).

    py -B -m audit.v06.prr_rehearsal produce --plan A|B --out DIR          one synthetic production, outside the repository
    py -B -m audit.v06.prr_rehearsal verify DIR1 DIR2                      two productions of one plan, commit and driver must be byte-identical
    py -B -m audit.v06.prr_rehearsal task --production DIR --out TASKDIR   the agent's folder, read-only, at the production's commit (hashes beside it)
    py -B -m audit.v06.prr_rehearsal tamper --production DIR --out FILE_DIR  a copy of RESULTS.json with two values changed (is compare.py blind?)

EVERYTHING THIS MODULE PRODUCES IS SYNTHETIC. Its numbers are no results of Tesaron and it does not stand for the run-specific PRR. It runs the
production code of the attempts, the analysis, RESULTS.json, F3_INPUTS/, the manifest and the package writing on development worlds; only the labels,
the true-reliability arm, the seeds, the constructed attempts and the identity fields of the chain are replaced. The production validity check reads
the truth of a world (for |H|); right after it the truth and the reliabilities are removed from the world, so that any later read stops the production.
No sealed file, salt, reference label or test world is used.

What it does not show: the chain, the salt, the seal and the reading of real labels; the branch `f6_ok` false (only the tests of part B cover it); a
decision other than the one that occurs; another machine.

Exit status: 0 done; 1 the production (or the comparison) is no success; 2 usage or a refusal (nothing is written). `seal`, `runner`, `sealed_labels`,
`sealed_eligibility`, the plasmode and the tests are never imported; `access.grant` is never called.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Callable

from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import package as PKG
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm import report as REPORT
from audit.v06.confirm import run_v06 as RUN
from audit.v06.confirm import seeds as SEEDS
from audit.v06.confirm.access import TruthAccess
from audit.v06.confirm.results import atom_text
from audit.v06.seeds import dev_seeds, perm_seed
from tesaron.enums import Channel
from tesaron.worlds import WorldGenerationError

__all__ = ["BOOTSTRAP_SEED", "EXIT_FAILED", "EXIT_OK", "EXIT_REFUSED", "MARKER_NAME", "PLANS", "Plan", "RECORD_NAME", "TAMPER_PATHS", "TRUTH_FIELDS",
           "TruthRemoved", "driver_hooks", "identity", "judge", "location_problem", "main", "produce", "read_git_state", "remove_truth",
           "seed_table", "synthetic_access", "synthetic_label", "synthetic_reliability", "synthetic_truth", "tamper", "task", "verify"]

ROOT = Path(__file__).resolve().parents[2]
EXIT_OK, EXIT_FAILED, EXIT_REFUSED = 0, 1, 2
MARKER_NAME = "SYNTHETIC_REHEARSAL.json"
RECORD_NAME = "PRODUCTION_RECORD.json"
STATEMENT = "Everything in this folder is synthetic and no result of Tesaron."
BOOTSTRAP_SEED = 739999
TRUTH_FIELDS = ("true_atoms", "base_facts", "source_reliabilities")
TASK_TEXTS = ("audit/v06/f3/INSTRUCTIONS_F3.md", "audit/v06/f3/OUTPUT_SCHEMA.json", "prereg/PREREG_v0.6.md")  # copied into the agent's folder by name


# ===================================================================================================== the plans
@dataclass(frozen=True)
class Plan:
    """The fixed data of one production. Attempt i uses the development draw i. The three kinds of constructed attempts are the generation failures,
    the validity rejections ((index, reason) pairs) and the ineligible attempts; every other attempt goes as it comes."""

    name: str
    n_required: int
    max_attempts: int
    generation_failures: frozenset
    rejections: tuple
    ineligible: frozenset
    full: bool  # True: exactly n_required worlds must be selected; False: fewer
    crit: float | None = None  # None: the pinned critical value

    def planned(self, i: int) -> tuple | None:
        """(status, validity reason) of a constructed attempt, or None."""
        if i in self.generation_failures:
            return "generation_failed", ""
        if i in dict(self.rejections):
            return "invalid", dict(self.rejections)[i]
        if i in self.ineligible:
            return "ineligible", ""
        return None

    def constructed(self) -> list:
        return sorted(set(self.generation_failures) | set(dict(self.rejections)) | set(self.ineligible))


PLANS = {
    "A": Plan("A", 30, 64, frozenset({2}), ((5, "H_lt_10"),), frozenset({9}), True),
    "B": Plan("B", 30, 64, frozenset(i for i in range(64) if i % 4 == 2),
              tuple((i, "H_lt_10" if i % 4 == 1 else "pcm_degenerate") for i in range(64) if i % 4 in (1, 3)), frozenset({8, 24}), False),
}


# ===================================================================================================== the synthetic data
def _sha256_of(text: str) -> bytes:
    return hashlib.sha256(text.encode("utf-8")).digest()


def synthetic_truth(seed: int, atom, all_classes: bool = False) -> bool:
    """T(atom) in the world with seed `seed`: the first byte of SHA-256 of `prr-rehearsal|<seed>|<atom>` is even. `all_classes` (an attempt planned
    as ineligible): every class atom is true."""
    if all_classes and kind_of(atom) == KIND_CLS:
        return True
    return _sha256_of(f"prr-rehearsal|{seed}|{atom_text(atom)}")[0] % 2 == 0


def synthetic_label(seed: int, claim, all_classes: bool = False) -> bool:
    """The claim (POS, atom) is correct iff T(atom), (NEG, atom) iff not T(atom)."""
    channel, atom = claim
    if channel is not Channel.POS and channel is not Channel.NEG:
        raise ValueError("a claim is (POS, atom) or (NEG, atom)")
    truth = synthetic_truth(seed, atom, all_classes)
    return truth if channel is Channel.POS else not truth


def synthetic_reliability(seed: int, source: str) -> float:
    return 0.55 + 0.40 * _sha256_of(f"prr-rehearsal|{seed}|source|{source}")[0] / 255


class _SyntheticLabels:
    """The label reader of one world. It gets the world's seed only, never the world."""

    def __init__(self, seed: int, all_classes: bool):
        self._seed, self._all_classes = seed, all_classes

    def claim_labels(self, claims) -> dict:
        return {c: synthetic_label(self._seed, c, self._all_classes) for c in claims}


def _attempt_of(seed: int) -> int:
    return seed - dev_seeds(0)[0]  # attempt i has the world seed of the development draw i


def synthetic_access(plan: Plan) -> TruthAccess:
    """The driver's own TruthAccess, built directly (never through `grant`): the synthetic labels and the synthetic reliabilities."""

    def labels(world):
        seed = world.seed
        return _SyntheticLabels(seed, _attempt_of(seed) in plan.ineligible)

    def true_support(world):
        seed = world.seed
        return {source: synthetic_reliability(seed, source) for source in (f"s{k}" for k in range(world.params.n_sources))}

    return TruthAccess(labels=labels, true_support=true_support)


def seed_table() -> SEEDS.SeedTable:
    """The development seeds as a real SeedTable (k = 0): world, encoding and split of draw i, the bootstrap seed, perm j = 730000 + j."""
    value = {"world": lambda i: dev_seeds(i)[0], "encoding": lambda i: dev_seeds(i)[1], "split": lambda i: dev_seeds(i)[2],
             "bootstrap": lambda i: BOOTSTRAP_SEED, "perm": perm_seed}
    return SEEDS.SeedTable(SEEDS.SeedRecord(role, i, 0, value[role](i)) for role, i in SEEDS.pairs())


# ===================================================================================================== the removal of the truth
class TruthRemoved(RuntimeError):
    """A use of a truth field that the driver removed. The message is a constant."""


def _refuse_use(self, *args, **kwargs):
    raise TruthRemoved("the truth of this world was removed after the validity check")


class _Removed:
    """What the driver puts in place of a truth field: every use raises `TruthRemoved`."""

    __slots__ = ()


for _name in ("__add__", "__and__", "__bool__", "__call__", "__contains__", "__eq__", "__format__", "__ge__", "__getattr__", "__getitem__", "__gt__",
              "__hash__", "__iter__", "__le__", "__len__", "__lt__", "__ne__", "__next__", "__or__", "__radd__", "__rand__", "__reduce_ex__",
              "__repr__", "__reversed__", "__ror__", "__rsub__", "__rxor__", "__str__", "__sub__", "__xor__"):
    setattr(_Removed, _name, _refuse_use)
_REMOVED = _Removed()


def remove_truth(world) -> None:
    for name in TRUTH_FIELDS:
        object.__setattr__(world, name, _REMOVED)  # the world is a frozen dataclass


def driver_hooks(plan: Plan) -> AT.Hooks:
    """`production_hooks()` with the constructed attempts and the removal of the truth right after the production validity check. The world and
    encoding hashes are computed by the attempt loop before the check."""
    base = AT.production_hooks()

    def generate(seed):
        if _attempt_of(seed) in plan.generation_failures:
            raise WorldGenerationError("constructed generation failure")
        return base.generate(seed)

    def validate(world, ctx, enc):
        reason = dict(plan.rejections).get(_attempt_of(world.seed))
        if reason is not None:  # constructed: the production check is not called
            return False, reason, 0
        answer = base.validate(world, ctx, enc)
        remove_truth(world)
        return answer

    return dataclasses.replace(base, generate=generate, validate=validate)


# ===================================================================================================== the runner of the rehearsal
def identity(plan_name: str) -> "_Identity":
    """The synthetic identity fields of the chain: the same for both plans but the salt digest, which names the plan."""

    def hex_of(text: str, length: int) -> str:
        return _sha256_of(f"prr-rehearsal|identity|{text}").hex()[:length]

    return _Identity(hex_of("core", 64), hex_of(f"salt_digest|{plan_name}", 64), hex_of("freeze_commit", 40), hex_of("salt_commit", 40),
                     hex_of("head", 40), hex_of("public_main", 40), 1)


@dataclass(frozen=True)
class _Identity:  # the fields of `runner.StartInfo`
    core: str
    salt_digest: str
    freeze_commit: str
    salt_commit: str
    head: str
    public_main: str
    n_public_refs: int


@dataclass(frozen=True)
class _RunResult:  # the fields of `runner.RunResult`
    result: PRIMARY.PrimaryResult
    lines: tuple


def _rehearsal_runner(plan: Plan, seen: dict) -> Callable:
    """The steps of `runner.confirmatory_run` without the seal: the same callbacks in the same order. `seen` keeps the structural outcome of the
    attempts (status, validity reason), no label, no score and no result."""

    def runner(repo, *, entry, mode, hooks, n_required, max_attempts, crit, on_start, on_seeds, progress):
        on_start(identity(plan.name))
        table = seed_table()
        on_seeds(table)
        f6_fixture = FID.f6_fixture()

        def report_attempt(attempt, status, world_hash, encoding_hash):
            seen[attempt] = (status, "")
            progress(attempt, status, world_hash, encoding_hash)

        attempts = AT.run_attempts(table, synthetic_access(plan), n_required=n_required, max_attempts=max_attempts, hooks=hooks,
                                   progress=report_attempt)
        seen.update({a.attempt: (a.status, a.reason) for a in attempts.attempts})
        result = PRIMARY.analyze(attempts, table.bootstrap, crit=crit, f6_fixture_problems=f6_fixture)
        return _RunResult(result, tuple(REPORT.lines(result.outcome, PRIMARY.report_data(result))))

    return runner


def judge(plan: Plan, exit_status: int, statuses: dict) -> tuple:
    """(whether every constructed attempt has its planned status, the reasons why the production is no success). `statuses`: {attempt: (status,
    validity reason)} of the attempts made."""
    problems = []
    if exit_status != 0:
        problems.append(f"the production ended with exit status {exit_status}")
    planned_ok = True
    for i in plan.constructed():
        want, got = plan.planned(i), statuses.get(i)
        if got == want:
            continue
        planned_ok = False
        problems.append(f"attempt {i}: planned {' '.join(want).strip()}, " + ("not made" if got is None else f"got {' '.join(got).strip()}"))
    selected = sum(1 for status, _ in statuses.values() if status == "eligible")
    if plan.full and selected != plan.n_required:
        problems.append(f"{selected} worlds selected, the plan needs exactly {plan.n_required}")
    if not plan.full and selected >= plan.n_required:
        problems.append(f"{selected} worlds selected, the plan needs fewer than {plan.n_required}")
    return planned_ok, problems


# ===================================================================================================== refusals and files
def location_problem(path, repo: Path = ROOT) -> str | None:
    """Why `path` cannot be a new output folder, or None: it contains the repository, is inside it (judged on the resolved path with
    `os.path.samefile`, so another spelling or case does not help) or exists already."""
    root = Path(repo).resolve()
    target = Path(os.path.abspath(path)).resolve()
    if target.exists() and any(os.path.samefile(target, parent) for parent in root.parents):
        return "the folder contains the repository"
    if any(folder.exists() and os.path.samefile(folder, root) for folder in (target, *target.parents)):
        return "the folder is inside the repository"
    if os.path.lexists(path) or target.exists():
        return "the folder exists already"
    return None


def read_git_state(repo: Path) -> tuple:
    """(HEAD commit, `git status --porcelain`) of `repo`, read only; GIT_OPTIONAL_LOCKS=0 in the child processes only."""
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}

    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True, check=True).stdout.decode("utf-8", errors="replace")

    return git("rev-parse", "HEAD").strip(), git("status", "--porcelain", "--untracked-files=all")


def _create(path: Path, data: bytes) -> None:
    with open(path, "xb") as fh:
        fh.write(data)


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _load(path: Path):
    return json.loads(path.read_bytes().decode("utf-8"))


def _run_dir(production: Path) -> Path:
    found = sorted(p for p in (Path(production) / PKG.RUN_ROOT).glob("run-*") if p.is_dir())
    if len(found) != 1:
        raise PKG.PackageProblem(f"{production} does not hold exactly one run directory")
    return found[0]


def _record_of(production: Path) -> tuple:
    """(marker, record) of a production folder."""
    return _load(Path(production) / MARKER_NAME), _load(Path(production) / RECORD_NAME)


def _successful_package(production: Path) -> tuple:
    """(marker, run directory) of a production that is a success and whose package verifies; PackageProblem, OSError or ValueError otherwise."""
    marker, record = _record_of(production)
    if record.get("success") is not True:
        raise PKG.PackageProblem("the production is not a success")
    run_dir = _run_dir(production)
    if PKG.verify_package(run_dir)[1] != record.get("manifest_sha256"):
        raise PKG.PackageProblem("the package is not the one of the production record")
    return marker, run_dir


def _clean_commit(git_state: Callable | None, repo: Path) -> tuple:
    """(HEAD commit, None) if git can be read and `repo` has no changed or untracked file, otherwise (None, why). `git_state(repo) -> (commit,
    porcelain status)` injects the git answer (tests); None: `read_git_state`."""
    try:
        commit, status = (git_state or read_git_state)(repo)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"git cannot be read ({type(exc).__name__})"
    if status.strip():
        return None, f"the repository has a changed or untracked file ({status.strip().splitlines()[0].strip()})"
    return commit, None


# ===================================================================================================== produce
def produce(plan: Plan, out, *, git_state: Callable | None = None, repo: Path = ROOT) -> RUN.Outcome:
    """One synthetic production into the new folder `out` (outside the repository). `git_state(repo) -> (commit, porcelain status)` injects the git
    answer (tests); the command line does not pass it. The outcome's lines are the paths and the manifest hash of `run_test` and the attempts by
    status; nothing of the analysis is printed."""
    problem = location_problem(out, repo)
    if problem is not None:
        return RUN.Outcome(EXIT_REFUSED, [], [f"refusing: {problem}"])
    commit, problem = _clean_commit(git_state, repo)
    if problem is not None:
        return RUN.Outcome(EXIT_REFUSED, [], [f"refusing: {problem}"])
    out = Path(os.path.abspath(out))
    out.mkdir(parents=True, exist_ok=False)
    _create(out / MARKER_NAME, PKG.canonical_bytes({"statement": STATEMENT, "plan": plan.name, "code_commit": commit,
                                                    "driver_sha256": PKG.sha256_hex(Path(__file__).read_bytes()), "started_utc": _now()}))
    seen: dict = {}
    t0 = time.perf_counter()
    result = RUN.run_test(out, hooks=driver_hooks(plan), n_required=plan.n_required, max_attempts=plan.max_attempts, crit=plan.crit,
                          runner=_rehearsal_runner(plan, seen), gitignore=lambda *args, **kwargs: None)
    seconds = round(time.perf_counter() - t0, 1)
    planned_ok, problems = judge(plan, result.exit_status, seen)
    by_status = {s: sum(1 for status, _ in seen.values() if status == s) for s in AT.STATUSES}
    _create(out / RECORD_NAME, PKG.canonical_bytes({
        "ended_utc": _now(), "seconds": seconds, "exit_status": result.exit_status, "manifest_sha256": result.manifest_sha256,
        "attempts_by_status": by_status, "planned_statuses_occurred": planned_ok, "selected_worlds": by_status["eligible"], "success": not problems}))
    lines = (list(result.lines) if result.run_dir is not None else []) + [
        "attempts by status: " + ", ".join(f"{s} {by_status[s]}" for s in AT.STATUSES)]
    if not problems:
        return RUN.Outcome(EXIT_OK, lines, [], result.run_dir, result.manifest_sha256)
    reason = "; ".join(problems[:3]) + (f" (and {len(problems) - 3} more)" if len(problems) > 3 else "")
    return RUN.Outcome(EXIT_FAILED, lines, [f"not a success: {reason}"], result.run_dir, result.manifest_sha256)


# ===================================================================================================== verify
def verify(first, second) -> RUN.Outcome:
    """Two productions of the same plan, commit and driver file: two different folders (the same one twice is refused), both successful with the
    package of their record (`_successful_package`), the run directories with the same name, files and bytes. Changes nothing."""
    try:
        same = os.path.samefile(first, second)
    except OSError:  # a folder that is not there is reported below
        same = False
    if same:
        return RUN.Outcome(EXIT_REFUSED, [], ["refusing: the two productions are the same folder"])
    try:
        markers = [_record_of(Path(d))[0] for d in (first, second)]
        dirs = [_run_dir(Path(d)) for d in (first, second)]
        files = [{p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()} for d in dirs]
    except (PKG.PackageProblem, OSError, ValueError) as exc:
        return RUN.Outcome(EXIT_FAILED, [], [f"cannot verify: {exc}"])
    manifest = files[0].get(PKG.MANIFEST_NAME)
    lines = [f"files: {len(files[0])}", f"manifest sha256: {None if manifest is None else PKG.sha256_hex(manifest)}"]
    messages = []
    for key, what in (("plan", "plan"), ("code_commit", "code commit"), ("driver_sha256", "driver file")):
        if markers[0].get(key) != markers[1].get(key):
            messages.append(f"the two productions are not of the same {what}")
    if dirs[0].name != dirs[1].name:
        lines.append(f"first difference: {dirs[0].name}")
    else:
        different = next((rel for rel in sorted(set(files[0]) | set(files[1])) if files[0].get(rel) != files[1].get(rel)), None)
        if different is not None:
            lines.append(f"first difference: {different}")
    identical = len(lines) == 2
    for d in (first, second):
        try:
            _successful_package(Path(d))
        except (PKG.PackageProblem, OSError, ValueError) as exc:
            messages.append(f"{d}: {exc}")
    if identical and not messages:
        return RUN.Outcome(EXIT_OK, lines + ["identical"])
    return RUN.Outcome(EXIT_FAILED, lines, messages)


# ===================================================================================================== task
def task(production, out, *, git_state: Callable | None = None, repo: Path = ROOT) -> RUN.Outcome:
    """The agent's folder `out`: the three texts of the repository and `inputs/`, a copy of the package's F3_INPUTS/, all read-only. The SHA-256 of
    every file goes to the lines and, with the code commit, to `<out>.sha256.json` beside the folder. Refuses a repository with a changed or
    untracked file and a HEAD that is not the code commit of the production, so the texts are those of the commit that made the inputs.
    `git_state` as in `produce`."""
    problem = location_problem(out, repo)
    out = Path(os.path.abspath(out))
    listing = out.parent / f"{out.name}.sha256.json"
    if problem is None and os.path.lexists(listing):
        problem = "the hash list beside the folder exists already"
    if problem is None:
        commit, problem = _clean_commit(git_state, repo)
    if problem is None:
        try:
            marker, run_dir = _successful_package(Path(production))
            if marker.get("code_commit") != commit:
                raise PKG.PackageProblem("HEAD is not the code commit of the production")
            contents = {Path(rel).name: (Path(repo) / rel).read_bytes() for rel in TASK_TEXTS}
            inputs = sorted(p for p in (run_dir / "F3_INPUTS").iterdir() if p.is_file())
            contents.update({f"inputs/{p.name}": p.read_bytes() for p in inputs})
        except (PKG.PackageProblem, OSError, ValueError) as exc:
            problem = str(exc)
    if problem is not None:
        return RUN.Outcome(EXIT_REFUSED, [], [f"refusing: {problem}"])
    (out / "inputs").mkdir(parents=True, exist_ok=False)
    for rel, data in contents.items():
        _create(out / rel, data)
        os.chmod(out / rel, 0o444)
    hashes = {rel: PKG.sha256_hex(data) for rel, data in sorted(contents.items())}
    _create(listing, PKG.canonical_bytes({"code_commit": commit, "files": hashes}))
    return RUN.Outcome(EXIT_OK, [f"{sha}  {rel}" for rel, sha in hashes.items()])


# ===================================================================================================== tamper
# per plan: the two values changed, one of class H1 and one descriptive (the classes are those of compare.py's schema annotation; a test checks them)
TAMPER_PATHS = {"A": ((("worlds", 0, "M_L"), "H1"), (("worlds", 0, "M_E"), "descriptive")),
                "B": ((("selection", "n_attempts"), "H1"), (("partial", "ineligible_components", "OC"), "descriptive"))}


def _smallest_change(value):
    """A different value of the same schema form: a count plus one; a fraction "p/q" with its numerator moved by one (towards [0, 1])."""
    if type(value) is int:
        return value + 1
    if isinstance(value, str) and value.count("/") == 1:
        p, q = (int(x) for x in value.split("/"))
        changed = Fraction(p + 1 if p < q else p - 1, q)
        return f"{changed.numerator}/{changed.denominator}"
    raise ValueError("the value to change is neither a count nor a fraction")


def _path_text(path: tuple) -> str:
    return "$" + "".join(f"[{key}]" if isinstance(key, int) else f".{key}" for key in path)


def tamper(production, out, *, paths: tuple | None = None, repo: Path = ROOT) -> RUN.Outcome:
    """A copy of RESULTS.json with exactly the two values of the plan changed, and TAMPERED.json, in the new folder `out`. The original is read
    only. `paths` injects the pair (tests with plans of other names)."""
    problem = location_problem(out, repo)
    if problem is None:
        try:
            marker, run_dir = _successful_package(Path(production))
            document = _load(run_dir / "RESULTS.json")
            changes = paths or TAMPER_PATHS[marker["plan"]]
            for path, _ in changes:
                node = document
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = _smallest_change(node[path[-1]])
        except (PKG.PackageProblem, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            problem = f"{type(exc).__name__}: {exc}"
    if problem is not None:
        return RUN.Outcome(EXIT_REFUSED, [], [f"refusing: {problem}"])
    out = Path(os.path.abspath(out))
    out.mkdir(parents=True, exist_ok=False)
    _create(out / "RESULTS.json", PKG.canonical_bytes(document))
    _create(out / "TAMPERED.json", PKG.canonical_bytes({"changes": [{"class": cls, "path": _path_text(path)} for path, cls in changes]}))
    return RUN.Outcome(EXIT_OK, [str(out / "RESULTS.json"), str(out / "TAMPERED.json")])


# ===================================================================================================== main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="py -B -m audit.v06.prr_rehearsal", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("produce")
    p.add_argument("--plan", required=True, choices=sorted(PLANS))
    p.add_argument("--out", required=True, type=Path)
    p = sub.add_parser("verify")
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    for name in ("task", "tamper"):
        p = sub.add_parser(name)
        p.add_argument("--production", required=True, type=Path)
        p.add_argument("--out", required=True, type=Path)
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "produce":
        out = produce(PLANS[args.plan], args.out)
    elif args.command == "verify":
        out = verify(args.first, args.second)
    elif args.command == "task":
        out = task(args.production, args.out)
    else:
        out = tamper(args.production, args.out)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for line in out.lines:
        print(line)
    for line in out.messages:
        print(line, file=sys.stderr)
    return out.exit_status


if __name__ == "__main__":
    sys.exit(main())
