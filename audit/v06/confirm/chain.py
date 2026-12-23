"""A3 (PREREG_v0.6 section 8 step 11): the chain checks before any truth is touched, modelled on the frozen
`audit.v05.runner.chain` and built from the same primitives of `audit.run_v02`.

`check(repo, core=None, mode="test", ...)` passes only if all of this holds, and returns a `ChainResult` (the only way to obtain one):
  - the manifest prereg/v06/FREEZE_v0.6.json verifies (`audit.freeze`) and, if an entry file is given, lists it;
  - the effective URL of the remote (`git ls-remote --get-url`) is exactly `PUBLIC_URL` (PREREG 8.10, "The public repository"; `CHAIN_REMOTE_URL`,
    checked before anything is listed or fetched);
  - the public remote is inventoried (`git ls-remote --refs`: every advertised ref, no HEAD, no peeled lines), every advertised ref
    is fetched explicitly into the private namespace refs/audit-v06/remote/ (cleared first; `--no-tags`, no local tag can clobber)
    and `<remote>/main` is updated from refs/heads/main; each fetched ref must equal its advertised id, `<remote>/main` must equal
    the advertised main, and each advertised id is peeled to a commit (an annotated tag is never compared as a tag object);
    after the comparisons the inventory is read again and must be unchanged. The decision uses the first inventory only;
  - exactly one commit (full history) touches the manifest and it is on origin/main, the manifest and every frozen file are
    tracked, unmodified and identical to their content in the freeze commit, and the manifest lists exactly the files that the
    freeze commit tracks under the manifest paths of PREREG section 9;
  - the addendum commit (the one commit that changes prereg/v06/FREEZE_RECORD.md after the freeze) is on origin/main;
  - run/v06/SALT.json is tracked, committed and unmodified, touched by exactly one commit (the salt commit; a merge that changes
    it counts); it names the freeze commit, carries the manifest's core hash and holds the salt, 64 lower-case hex digits;
  - the publication order of the salt (PREREG 8.10, safeguard A), in `salt_commit_location_rule`, in this order: the addendum
    commit is an ancestor of the salt commit, the salt commit an ancestor of HEAD; mode "test": the salt commit is reachable from
    NONE of the advertised refs (each peeled commit tested with `git merge-base --is-ancestor`); mode "reproduce": it is an
    ancestor of the verified public main;
  - the working tree is clean, every untracked AND every ignored file counted (`git status --porcelain=v1 -z --ignored=traditional
    --untracked-files=all`, NUL-parsed; the author's N2 extended on 2026-12-07, in both modes): the only permitted entry is the ignored run log
    `!! run/v06/RUN_LOG.jsonl`, and there is no exemption for `__pycache__`; a failing or unparseable status is a failure;
  - the index flags (PREREG 8.10.5, "Index flags and caches"; `CHAIN_INDEX_FLAGS`, both modes): `git ls-files -v --full-name -z` with the file-system
    monitor and the untracked cache switched off lists every tracked path with the tag `H` and nothing else: a lower-case tag (assume-unchanged),
    `S` (skip-worktree), `M` or any other tag fails, naming the first path and its tag; a flag is never removed here;
  - the file-system audit (PREREG 8.10.5, "The file-system audit"; `CHAIN_FS_AUDIT`, both modes, after the clean tree): the working tree is walked on
    the file system itself (`fs_audit`), because git never lists a path that has a `.git` component;
  - nothing else after the freeze (PREREG 8.10.5; `CHAIN_AFTER_FREEZE`): the paths in which the freeze commit and HEAD differ
    (`git diff --name-only --no-renames -z`) are, in mode "test", exactly the freeze record, SALT.json and SALT_RECORD.json, and HEAD is the salt
    commit; in mode "reproduce" each is one of these three, lies under `run/v06/` or `prereg/v06/reviews/` or ends in `.md`, and none has an ending
    from which Python can load code;
  - the salt's digest (`confirm.salt.digest`) equals the digest recorded in the freeze record's addendum
    (`confirm.salt.addendum_digest`, the reader of U1; a different reader may be injected by tests). The ten fields of SALT.json,
    the record and the addendum's commit are checked by the separate `confirm.salt.precheck`.
Every failure raises `ChainFailure` with a code of its own.
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

from audit.run_v02 import (
    Refused, _batches, check_committed_clean, check_frozen_tree, check_pushed, is_ancestor, manifest_repo_paths,
    unique_commit, verify_freeze,
)
from audit.v06.confirm import salt as SALT

__all__ = ["CODES", "MODES", "ChainFailure", "ChainResult", "FROZEN_PATHS", "MANIFEST_REL", "PUBLIC_URL", "SALT_REL", "check", "check_coverage",
           "fs_audit", "is_study_json", "parse_index_flags", "parse_status_z", "remote_refs", "remote_snapshot", "require_passed", "salt_commit_location_rule", "tracked_manifest_files", "tracked_paths"]

MANIFEST_REL = "prereg/v06/FREEZE_v0.6.json"
SALT_REL = "run/v06/SALT.json"
PUBLIC_URL = "https://github.com/Mukanto/Tesaron.git"  # "public" in PREREG 8.10 means this address (2026-12-23)
AFTER_FREEZE_FOLDERS = ("run/v06/", "prereg/v06/reviews/")  # mode "reproduce": what a published run may add
CODE_ENDINGS = (".py", ".pyw", ".pyc", ".pyd", ".dll", ".so", ".pth", ".zip")  # endings from which Python can load code
STUDY_FOLDER = "prereg/v06"
PLAN_REL = "prereg/v06/PLAN_v0.6_A7b.md"
# PREREG section 9, files in the manifest, in the order of the list there (the .json files directly in prereg/v06/ are added)
FROZEN_PATHS = ("prereg/PREREG_v0.6.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", PLAN_REL, "tesaron", "audit",
                "pyproject.toml", "tests")
STUDY_JSON = re.compile(r"prereg/v06/[^/]+\.json")
_HEX64 = re.compile(r"[0-9a-f]{64}")

MODES = ("test", "reproduce")
CODES = ("CHAIN_MANIFEST", "CHAIN_ENTRY", "CHAIN_MANIFEST_COMMIT", "CHAIN_REMOTE_FETCH", "CHAIN_REMOTE_MISMATCH",
         "CHAIN_REMOTE_UNRESOLVED", "CHAIN_REMOTE_CHANGED", "CHAIN_FREEZE_NOT_PUSHED", "CHAIN_FROZEN_TREE",
         "CHAIN_COVERAGE", "CHAIN_CORE_MISMATCH", "CHAIN_SALT_FILE", "CHAIN_SALT_COMMIT", "CHAIN_ADDENDUM_COMMIT",
         "CHAIN_ADDENDUM_NOT_PUBLIC", "CHAIN_SALT_ORDER", "CHAIN_SALT_NOT_IN_HEAD", "CHAIN_SALT_PUBLIC", "CHAIN_SALT_NOT_PUBLIC",
         "CHAIN_REMOTE_REFS", "CHAIN_REMOTE_URL", "CHAIN_INDEX_FLAGS", "CHAIN_TREE_DIRTY", "CHAIN_FS_AUDIT", "CHAIN_AFTER_FREEZE", "CHAIN_SALT_CONTENT", "CHAIN_ADDENDUM_UNREADABLE", "CHAIN_ADDENDUM_MISMATCH")

_SEAL = object()


class ChainFailure(Exception):
    """A chain check failed. `code` is one of CODES; the message never carries a result."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass(frozen=True)
class ChainResult:
    """Proof that every chain check passed. Built only by `check`."""

    core: str
    salt: str
    freeze_commit: str
    salt_commit: str
    _seal: object = None
    head: str = ""  # HEAD, the public main and the number of public refs that the check saw: the run log's chain event records them
    public_main: str = ""
    n_public_refs: int = 0

    def __post_init__(self):
        if self._seal is not _SEAL:
            raise TypeError("a ChainResult is produced only by chain.check")


def require_passed(token) -> ChainResult:
    """The token itself if it is a genuine ChainResult of `check`; TypeError otherwise."""
    if not isinstance(token, ChainResult) or token._seal is not _SEAL:
        raise TypeError("the chain check has not passed")
    return token


def is_study_json(rel: str, manifest_rel: str = MANIFEST_REL) -> bool:
    """A file of prereg/v06 that the manifest lists besides the plan: a .json directly in the folder, not the manifest itself."""
    return bool(STUDY_JSON.fullmatch(rel)) and rel != manifest_rel


def tracked_manifest_files(tracked, manifest_rel: str = MANIFEST_REL) -> set:
    """From the names `git ls-tree -r` gives under the manifest paths, the files the manifest must list: everything under the
    frozen paths, and under prereg/v06 only the plan and the .json files directly in the folder except the manifest."""
    out = set()
    for name in tracked:
        if name.startswith(STUDY_FOLDER + "/"):
            if name == PLAN_REL or is_study_json(name, manifest_rel):
                out.add(name)
        else:
            out.add(name)
    return out


def check_coverage(repo: Path, freeze_commit: str, manifest_path: Path) -> None:
    """The manifest lists exactly the files that the freeze commit tracks under the manifest paths of PREREG section 9."""
    tracked = []
    for batch in _batches([*FROZEN_PATHS, STUDY_FOLDER]):
        res = subprocess.run(["git", "ls-tree", "-r", "--name-only", freeze_commit, "--", *batch], cwd=repo,
                             capture_output=True, text=True)
        if res.returncode != 0:
            raise Refused("cannot list the files of the freeze commit")
        tracked += [line for line in res.stdout.splitlines() if line]
    manifest_rel = manifest_path.resolve().relative_to(repo.resolve()).as_posix()
    wanted = tracked_manifest_files(sorted(set(tracked)), manifest_rel)
    listed = set(manifest_repo_paths(repo, manifest_path)) - {manifest_rel}
    missing, extra = sorted(wanted - listed), sorted(listed - wanted)
    if missing or extra:
        what = [f"tracked but not in the manifest: {missing[0]}"] if missing else []
        what += [f"in the manifest but not tracked under the manifest paths: {extra[0]}"] if extra else []
        raise Refused("the manifest does not cover the frozen tree (" + "; ".join(what) + ")")


def _public_ref(remote: str) -> str:
    return f"{remote}/main"


NAMESPACE = "refs/audit-v06/remote/"
_ID = re.compile(r"[0-9a-f]{40}")


def _check_url(repo: Path, remote: str, expected: str) -> None:
    """The effective URL of `remote` (after any `url.*.insteadOf` rewriting) is exactly `expected`: a remote of another address cannot stand for
    the public repository."""
    res = subprocess.run(["git", "ls-remote", "--get-url", remote], cwd=repo, capture_output=True, text=True)
    if res.returncode != 0 or res.stdout.rstrip("\n") != expected:
        raise Refused(f"the URL of the remote {remote} is not {expected}")


def _after_freeze(repo: Path, freeze_commit: str, salt_commit: str, mode: str, salt_rel: str) -> str:
    """PREREG 8.10.5, "Nothing else after the freeze": the manifest shows that the frozen files are unchanged, not that no file was added. Returns HEAD."""
    head = _rev(repo, "HEAD")
    res = subprocess.run(["git", "diff", "--name-only", "--no-renames", "--ignore-submodules=none", "-z", freeze_commit, "HEAD"], cwd=repo,
                         capture_output=True)
    if head is None or res.returncode != 0 or (res.stdout and not res.stdout.endswith(b"\0")):
        raise Refused("the paths changed since the freeze commit cannot be listed")
    changed = [field.decode("utf-8", "surrogateescape") for field in res.stdout.split(b"\0")[:-1]]
    three = {SALT.FREEZE_RECORD_REL, salt_rel, SALT.RECORD_REL}
    if mode == "test":
        if head != salt_commit:
            raise Refused("HEAD is not the salt commit")
        if set(changed) != three:
            other, missing = sorted(set(changed) - three), sorted(three - set(changed))
            what = f"changed besides the three files: {other[0]}" if other else f"not changed: {missing[0]}"
            raise Refused(f"HEAD differs from the freeze commit in another set of files than the three of the salt ({what})")
        return head
    for path in changed:
        allowed = path in three or path.startswith(AFTER_FREEZE_FOLDERS) or path.endswith(".md")
        if not allowed or path.lower().endswith(CODE_ENDINGS):
            raise Refused(f"added or changed since the freeze: {path}")
    return head


def remote_refs(repo: Path, remote: str) -> list:
    """The inventory: [(object id, ref name)] of every ref the public remote advertises, `git ls-remote --refs` (no HEAD, no peeled
    `^{}` lines). Every line must be an id, a tab and a name under refs/; an empty list or a listing error is refused."""
    res = subprocess.run(["git", "ls-remote", "--refs", remote], cwd=repo, capture_output=True, text=True)
    if res.returncode != 0:
        raise Refused("the public remote's refs cannot be listed")
    out = []
    for line in res.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) != 2 or not _ID.fullmatch(parts[0]) or not parts[1].startswith("refs/"):
            raise Refused("an unreadable line of the public remote's ref list")
        out.append((parts[0], parts[1]))
    if not out:
        raise Refused("the public remote lists no refs")
    return out


@dataclass(frozen=True)
class RemoteSnapshot:
    inventory: tuple  # the first inventory, ((id, ref), ...)
    peeled: dict  # ref -> the commit its advertised id peels to


def _clear_namespace(repo: Path) -> None:
    res = subprocess.run(["git", "for-each-ref", "--format=%(refname)", NAMESPACE], cwd=repo, capture_output=True, text=True)
    if res.returncode != 0:
        raise Refused("the private namespace cannot be listed")
    names = [n for n in res.stdout.splitlines() if n]
    if names:
        payload = "".join(f"delete {n}\n" for n in names).encode("utf-8")  # bytes: no CRLF translation on Windows
        if subprocess.run(["git", "update-ref", "--stdin"], cwd=repo, input=payload, capture_output=True).returncode != 0:
            raise Refused("the private namespace cannot be cleared")


def _fetch_inventory(repo: Path, remote: str, inventory) -> None:
    """Every advertised ref into the private namespace, and `<remote>/main` from refs/heads/main; no tags."""
    specs = [f"+{ref}:{NAMESPACE}{ref}" for _, ref in inventory] + [f"+refs/heads/main:refs/remotes/{remote}/main"]
    for batch in _batches(specs):
        res = subprocess.run(["git", "fetch", "--no-tags", remote, *batch], cwd=repo, capture_output=True, text=True)
        if res.returncode != 0:
            raise Refused("an advertised ref cannot be fetched")


def _rev(repo: Path, name: str):
    res = subprocess.run(["git", "rev-parse", "--verify", "--quiet", name], cwd=repo, capture_output=True, text=True)
    return res.stdout.strip() if res.returncode == 0 else None


def remote_snapshot(repo: Path, remote: str = "origin", list_refs=remote_refs, after_fetch=None) -> RemoteSnapshot:
    """Steps 1 to 5 of the remote inventory (module docstring). `list_refs` lists the advertised refs; `after_fetch(repo, remote)`
    is a hook called right after the fetch (tests only)."""
    inventory = tuple(_step("CHAIN_REMOTE_REFS", list_refs, repo, remote))
    _step("CHAIN_REMOTE_FETCH", _clear_namespace, repo)
    _step("CHAIN_REMOTE_FETCH", _fetch_inventory, repo, remote, inventory)
    if after_fetch is not None:
        after_fetch(repo, remote)
    for sha, ref in inventory:
        if _step("CHAIN_REMOTE_MISMATCH", _rev, repo, NAMESPACE + ref) != sha:
            raise ChainFailure("CHAIN_REMOTE_MISMATCH", f"the fetched copy of {ref} differs from the advertised id")
    advertised_main = dict((ref, sha) for sha, ref in inventory).get("refs/heads/main")
    if advertised_main is None or _step("CHAIN_REMOTE_MISMATCH", _rev, repo, f"refs/remotes/{_public_ref(remote)}") != advertised_main:
        raise ChainFailure("CHAIN_REMOTE_MISMATCH", f"{_public_ref(remote)} differs from the advertised refs/heads/main (or it is missing)")
    peeled = {}
    for sha, ref in inventory:
        commit = _step("CHAIN_REMOTE_UNRESOLVED", _rev, repo, f"{sha}^{{commit}}")
        if commit is None:
            raise ChainFailure("CHAIN_REMOTE_UNRESOLVED", f"the advertised id of {ref} does not resolve to a commit")
        peeled[ref] = commit
    return RemoteSnapshot(inventory, peeled)


def _ancestor_rc(repo: Path, ancestor: str, descendant: str) -> int:
    """The exit code of `git merge-base --is-ancestor`: 0 yes, 1 no, anything else an error."""
    return subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, descendant], cwd=repo, capture_output=True).returncode


def salt_commit_location_rule(repo: Path, freeze_commit: str, addendum_commit: str, salt_commit: str, mode: str = "test",
                              remote: str = "origin", salt_rel: str = SALT_REL, snapshot: RemoteSnapshot | None = None,
                              list_refs=remote_refs) -> None:
    """WHERE the commit of SALT.json must be: the publication order of the salt (PREREG 8.10 steps 4, 5 and 8; the author's
    safeguard A). In order: the addendum commit is a strict ancestor of the salt commit (CHAIN_SALT_ORDER), the salt commit is an
    ancestor of (or equal to) HEAD (CHAIN_SALT_NOT_IN_HEAD), then the remote checks on the verified inventory. Mode "test": the
    salt commit is reachable from NONE of the advertised refs. Mode "reproduce": it is on the public main. After the comparisons
    the inventory is listed again and must equal the first (CHAIN_REMOTE_CHANGED). `snapshot=None` takes one now."""
    if mode not in MODES:
        raise ValueError("mode must be 'test' or 'reproduce'")
    if addendum_commit == salt_commit or not _step("CHAIN_SALT_ORDER", is_ancestor, repo, addendum_commit, salt_commit):
        raise ChainFailure("CHAIN_SALT_ORDER", f"{salt_rel} is not committed in a descendant of the addendum commit")
    if not _step("CHAIN_SALT_NOT_IN_HEAD", is_ancestor, repo, salt_commit, "HEAD"):
        raise ChainFailure("CHAIN_SALT_NOT_IN_HEAD", "the salt commit is not an ancestor of HEAD")
    snapshot = snapshot or remote_snapshot(repo, remote, list_refs)
    if mode == "reproduce":
        _step("CHAIN_SALT_NOT_PUBLIC", check_pushed, repo, salt_commit, "the salt commit", _public_ref(remote))
    else:
        for sha, ref in snapshot.inventory:
            rc = _step("CHAIN_REMOTE_REFS", _ancestor_rc, repo, salt_commit, snapshot.peeled[ref])
            if rc == 0:
                raise ChainFailure("CHAIN_SALT_PUBLIC", f"the salt commit is reachable from the public ref {ref}")
            if rc != 1:
                raise ChainFailure("CHAIN_REMOTE_REFS", f"the public ref {ref} cannot be compared with the salt commit")
    again = tuple(_step("CHAIN_REMOTE_REFS", list_refs, repo, remote))
    if set(again) != set(snapshot.inventory):
        raise ChainFailure("CHAIN_REMOTE_CHANGED", "the public remote's refs changed while the chain was checked")


def _step(code: str, fn, *args, **kwargs):
    """Call `fn`; a ChainFailure passes unchanged, a `Refused` and any other `Exception` (not BaseException) become a
    ChainFailure with this step's code, so that no uncoded exception escapes the chain check (A3)."""
    try:
        return fn(*args, **kwargs)
    except ChainFailure:
        raise
    except Refused as exc:
        raise ChainFailure(code, str(exc)) from exc
    except Exception as exc:
        raise ChainFailure(code, f"{type(exc).__name__} in {getattr(fn, '__name__', 'step')}: {exc}") from exc


NO_CACHES = ("-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false")  # a status that does not rely on the caches git can keep in the index
STATUS_COMMAND = ("git", *NO_CACHES, "status", "--porcelain=v1", "-z", "--ignored=traditional", "--untracked-files=all")
INDEX_COMMAND = ("git", *NO_CACHES, "ls-files", "-v", "--full-name", "-z")
TRACKED_COMMAND = ("git", "-c", "core.fsmonitor=false", "ls-files", "-z", "--full-name")
LOG_PATH = "run/v06/RUN_LOG.jsonl"  # the only permitted untracked file
ALLOWED_ENTRY = ("!!", "run/v06/RUN_LOG.jsonl")  # the only entry a clean tree may show: the ignored run log (PREREG 8.10.5 "Ignored paths", 3a-1)


def parse_status_z(out: bytes) -> list:
    """[(XY, path)] of `git status --porcelain=v1 -z` output: NUL-separated `XY PATH` entries; a rename or a copy (X or Y is R or C) is followed by a
    second field, the original path, which is consumed. ValueError for anything that does not parse (a short entry, no space after XY, a
    missing original path, no final NUL)."""
    if isinstance(out, str):
        out = out.encode("utf-8", "surrogateescape")
    if not out:
        return []
    if not out.endswith(b"\0"):
        raise ValueError("the status output does not end with a NUL")
    fields = out[:-1].split(b"\0")
    entries, i = [], 0
    while i < len(fields):
        field = fields[i]
        if len(field) < 4 or field[2:3] != b" ":
            raise ValueError("an unreadable status entry")
        xy, path = field[:2].decode("ascii", "replace"), field[3:].decode("utf-8", "surrogateescape")
        i += 1
        if "R" in xy or "C" in xy:
            if i >= len(fields):
                raise ValueError("a rename entry without its original path")
            i += 1
        entries.append((xy, path))
    return entries


def _tree_clean(repo: Path) -> None:
    """The clean-tree check of PREREG 8.10.5, "Ignored paths" (author, N2 extended on 2026-12-07; both modes): the status with ignored paths listed
    file by file and every untracked file counted (`STATUS_COMMAND`, NUL-separated) must be empty apart from at most the one entry
    `!! run/v06/RUN_LOG.jsonl`. Everything else fails: a modified, staged, untracked or ignored path (`__pycache__` contents included, no exemption),
    whether git ignores it through `.gitignore`, `.git/info/exclude` or `core.excludesFile`. A nonzero exit status or output that does not parse fails
    too (fail-closed)."""
    res = subprocess.run(list(STATUS_COMMAND), cwd=repo, capture_output=True)
    if res.returncode != 0:
        raise Refused("the working tree is not clean (or its status cannot be read)")
    try:
        entries = parse_status_z(res.stdout)
    except ValueError as exc:
        raise Refused(f"the working tree is not clean (or its status cannot be read): {exc}") from exc
    unexpected = [e for e in entries if e != ALLOWED_ENTRY]
    if unexpected:
        xy, path = unexpected[0]
        raise Refused(f"the working tree is not clean: {len(unexpected)} unexpected path(s), the first is `{xy} {path}`")


def parse_index_flags(out: bytes) -> list:
    """[(tag, path)] of `git ls-files -v -z` output: NUL-terminated `TAG PATH` entries. ValueError for output that does not parse."""
    if isinstance(out, str):
        out = out.encode("utf-8", "surrogateescape")
    if not out:
        return []
    if not out.endswith(b"\0"):
        raise ValueError("the index listing does not end with a NUL")
    entries = []
    for field in out[:-1].split(b"\0"):
        if len(field) < 3 or field[1:2] != b" ":
            raise ValueError("an unreadable index entry")
        entries.append((field[:1].decode("ascii", "replace"), field[2:].decode("utf-8", "surrogateescape")))
    return entries


def _index_flags(repo: Path) -> None:
    """PREREG 8.10.5, "Index flags and caches", rule 1 (both modes): every tracked path carries the tag `H`. A lower-case tag (assume-unchanged, or a
    file-system-monitor mark), `S` (skip-worktree), `M` (unmerged) or any other tag fails with the first offending path and its tag. A nonzero exit status
    or output that does not parse fails (fail-closed). Flags are never removed automatically."""
    res = subprocess.run(list(INDEX_COMMAND), cwd=repo, capture_output=True)
    if res.returncode != 0:
        raise Refused("the index flags cannot be read")
    try:
        entries = parse_index_flags(res.stdout)
    except ValueError as exc:
        raise Refused(f"the index flags cannot be read: {exc}") from exc
    for tag, path in entries:
        if tag != "H":
            raise Refused(f"the index entry `{path}` has the tag `{tag}` (only `H` is permitted)")


def _is_reparse(info) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def tracked_paths(repo: Path) -> set:
    """The canonical inventory of tracked paths (`git ls-files -z --full-name`), decoded as strict UTF-8, in the POSIX form git prints."""
    res = subprocess.run(list(TRACKED_COMMAND), cwd=repo, capture_output=True)
    if res.returncode != 0:
        raise Refused("the tracked paths cannot be listed")
    out = res.stdout
    if out and not out.endswith(b"\0"):
        raise Refused("the tracked path listing does not end with a NUL")
    try:
        return {field.decode("utf-8", "strict") for field in out.split(b"\0")[:-1]}
    except UnicodeDecodeError as exc:
        raise Refused("a tracked path is not UTF-8") from exc


def fs_audit(repo: Path, tracked: set | None = None, permitted_untracked: tuple = (LOG_PATH,)) -> None:
    """PREREG 8.10.5, "The file-system audit" (both modes): the working tree is walked on the file system itself with `os.scandir`, links never followed
    (`lstat`, and on Windows the reparse-point attribute). The root `.git` must be a directory that is neither a link nor a reparse point and is not
    walked (a `.git` FILE at the root fails); any other entry named `.git` below the root fails, file or directory, and is not entered. A symbolic link,
    a junction or any other reparse point fails (the repository tracks no mode 120000 entry). A regular file must be a tracked path (exact, case
    included) or the run log. A directory is permitted only as an ancestor of a permitted file and must contain one; an empty directory (an emptied
    `__pycache__` too) fails. Any other kind of entry fails. The error names the first unexpected entry and its kind. Fail-closed: an OSError is a
    failure."""
    root = Path(repo)
    allowed = set(tracked_paths(root) if tracked is None else tracked) | set(permitted_untracked)
    ancestors = {parent for path in allowed for parent in _ancestors(path)}
    try:
        top = os.lstat(root / ".git")
    except OSError as exc:
        raise Refused("the root `.git` cannot be examined") from exc
    if _is_reparse(top) or not stat.S_ISDIR(top.st_mode):
        raise Refused("unexpected `.git` at the root: not a plain directory (a file, a link or a reparse point)")

    def walk(rel: str) -> int:
        """The number of permitted files at and below the directory `rel` ('' is the root)."""
        found = 0
        with os.scandir(root / rel if rel else root) as it:
            entries = sorted(it, key=lambda e: e.name)
        for entry in entries:
            path = f"{rel}/{entry.name}" if rel else entry.name
            if entry.name == ".git":
                if rel:
                    raise Refused(f"unexpected entry named `.git` below the root: {path}")
                continue  # the root metadata directory, validated above and not walked
            info = os.lstat(entry.path)
            if stat.S_ISLNK(info.st_mode) or _is_reparse(info):
                raise Refused(f"unexpected link or reparse point: {path}")
            if stat.S_ISDIR(info.st_mode):
                if path not in ancestors:
                    raise Refused(f"unexpected directory (not the ancestor of a permitted file): {path}")
                count = walk(path)
                if count == 0:
                    raise Refused(f"unexpected directory (it holds no permitted file): {path}")
                found += count
            elif stat.S_ISREG(info.st_mode):
                if path not in allowed:
                    raise Refused(f"unexpected file: {path}")
                found += 1
            else:
                raise Refused(f"unexpected entry of another kind: {path}")
        return found

    try:
        walk("")
    except OSError as exc:
        raise Refused(f"the file system cannot be audited: {type(exc).__name__}") from exc


def _ancestors(path: str) -> list:
    parts = path.split("/")
    return ["/".join(parts[:i]) for i in range(1, len(parts))]


def check(repo: Path, core: str | None = None, *, mode: str = "test", remote: str = "origin", list_refs=remote_refs,
          after_fetch=None, read_addendum_digest=SALT.addendum_digest, entry: Path | None = None,
          manifest_rel: str = MANIFEST_REL, salt_rel: str = SALT_REL, public_url: str | None = None) -> ChainResult:
    """Every chain check of PREREG section 8 steps 10 and 11; see the module docstring. `core`, if given, must equal the
    manifest's core hash. `list_refs` and `after_fetch` make the remote steps injectable (tests). `read_addendum_digest(repo)` returns the digest
    recorded in the freeze record's addendum (a 64-character string); it raises `Refused` (the default raises `PrecheckFailure`)
    if the addendum cannot be read. `public_url` is the address the remote must have (None: `PUBLIC_URL`; only tests give another one,
    the command has no option for it)."""
    if mode not in MODES:
        raise ValueError("mode must be 'test' or 'reproduce'")
    repo = Path(repo)
    manifest_path = repo / manifest_rel
    manifest_core = _step("CHAIN_MANIFEST", verify_freeze, manifest_path, None)
    if entry is not None:
        _step("CHAIN_ENTRY", verify_freeze, manifest_path, entry)
    if core is not None and core != manifest_core:
        raise ChainFailure("CHAIN_CORE_MISMATCH", "the core hash differs from the core hash of the verified manifest")
    freeze_commit = _step("CHAIN_MANIFEST_COMMIT", unique_commit, repo, manifest_rel)
    _step("CHAIN_REMOTE_URL", _check_url, repo, remote, PUBLIC_URL if public_url is None else public_url)
    snapshot = remote_snapshot(repo, remote, list_refs, after_fetch)
    public = _public_ref(remote)
    _step("CHAIN_FREEZE_NOT_PUSHED", check_pushed, repo, freeze_commit, "the freeze commit", public)
    _step("CHAIN_FROZEN_TREE", check_frozen_tree, repo, freeze_commit, manifest_path)
    _step("CHAIN_COVERAGE", check_coverage, repo, freeze_commit, manifest_path)
    _step("CHAIN_SALT_FILE", check_committed_clean, repo, salt_rel)
    salt_commit = _step("CHAIN_SALT_COMMIT", unique_commit, repo, salt_rel)
    addendum_commit = _step("CHAIN_ADDENDUM_COMMIT", SALT.addendum_commit_of, repo, freeze_commit)
    _step("CHAIN_ADDENDUM_NOT_PUBLIC", check_pushed, repo, addendum_commit, "the addendum commit", public)
    salt_commit_location_rule(repo, freeze_commit, addendum_commit, salt_commit, mode, remote, salt_rel, snapshot, list_refs)
    _step("CHAIN_INDEX_FLAGS", _index_flags, repo)
    _step("CHAIN_TREE_DIRTY", _tree_clean, repo)
    _step("CHAIN_FS_AUDIT", fs_audit, repo)
    head = _step("CHAIN_AFTER_FREEZE", _after_freeze, repo, freeze_commit, salt_commit, mode, salt_rel)  # after the working tree: of committed files
    try:
        doc = json.loads((repo / salt_rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ChainFailure("CHAIN_SALT_CONTENT", f"{salt_rel} is not readable JSON") from exc
    if not isinstance(doc, dict) or doc.get("freeze_commit") != freeze_commit:
        raise ChainFailure("CHAIN_SALT_CONTENT", f"{salt_rel} does not name the freeze commit")
    if doc.get("core_sha256") != manifest_core:
        raise ChainFailure("CHAIN_SALT_CONTENT", f"{salt_rel} core_sha256 differs from the core hash of the verified manifest")
    salt = doc.get("salt")
    if not isinstance(salt, str) or not _HEX64.fullmatch(salt):
        raise ChainFailure("CHAIN_SALT_CONTENT", f"{salt_rel} has no salt of 32 random bytes (64 lower-case hex digits)")
    try:
        recorded = read_addendum_digest(repo)
    except ChainFailure:
        raise
    except Exception as exc:  # Refused or anything else the reader raises
        raise ChainFailure("CHAIN_ADDENDUM_UNREADABLE", f"{type(exc).__name__}: {exc}") from exc
    if not isinstance(recorded, str) or recorded != SALT.digest(salt):
        raise ChainFailure("CHAIN_ADDENDUM_MISMATCH", "the salt's digest differs from the digest in the freeze record's addendum")
    public_main = dict((ref, sha) for sha, ref in snapshot.inventory)["refs/heads/main"]
    return ChainResult(manifest_core, salt, freeze_commit, salt_commit, _SEAL, head, public_main, len(snapshot.inventory))
