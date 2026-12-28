"""Tesaron v0.8, PREREG v0.8 section 8 step 2: the Independent session draws the salt once and writes its record. Standard library and git only.

    py -B salt_draw_v08.py --clone PATH --freeze-commit HEX40 --core HEX64 --task TASK --out FOLDER/SALT_RECORD.json

    py -B salt_draw_v08.py --read FOLDER/SALT_RECORD.json      # draws nothing: the digest of a whole record, again

--clone is this session's own clone of the public repository; FOLDER is its own task folder, which it shows to nobody. Before any random byte is asked
for, the script reserves the record and the file with its hash, reads the public `main` itself, with the time of this machine's clock, and checks:
`main` is the freeze commit, it is the only commit that touches the manifest, the manifest in it has the given core and the purpose of the study, its
date lies before now, this clone has not been used for a draw of this freeze, and the record will have the written form. A refusal removes the
reserved files; no salt was drawn, and the call may be repeated. Until the salt stands in it, the record holds the mark UNFINISHED DRAW and no JSON.
If that mark is found after a stop, the salt is lost: nothing is drawn again, and the author is told. After the draw the record stands as bytes with
LF, read-only. Printed: only the SHA-256 of the 64 characters of the salt (ASCII, no line end; PREREG v0.8 section 8 step 4), which goes to the
designer. The SHA-256 of the record stands beside it and is not given away before the release.
Exit status: 0 drawn, 3 refused and nothing drawn, 4 drawn, but the disk did not confirm the write: copy the record to another disk, then tell the author."""
import argparse, hashlib, json, os, re, secrets, stat, subprocess, sys, time
from datetime import datetime, timezone

URL = "https://github.com/Mukanto/Tesaron.git"
MANIFEST = "prereg/v08/FREEZE_v0.8.json"
FORM, TIME = "%Y-%m-%dT%H:%M:%S.%fZ", re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z")


class Refusal(Exception):
    """Nothing was drawn."""


def git(clone, *a) -> str:
    r = subprocess.run(["git", *a], cwd=clone, capture_output=True)
    if r.returncode:
        raise Refusal(f"git {a[0]} failed: {r.stderr.decode(errors='replace').strip()[:200]}")
    return r.stdout.decode("utf-8")


def now() -> datetime:
    return datetime.now(timezone.utc)


def record_bytes(doc: dict) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def facts(clone, url, freeze, core, task) -> dict:
    """Everything of the record but the salt and the time of the draw, read from the public repository; Refusal otherwise."""
    for value, n in ((freeze, 40), (core, 64)):
        if not re.fullmatch(f"[0-9a-f]{{{n}}}", value):
            raise Refusal(f"not {n} lower-case hexadecimal characters: {value!r}")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", task):
        raise Refusal("the task id holds other characters than letters, digits, _ . -")
    line = git(clone, "ls-remote", "--refs", url, "refs/heads/main").split()
    seen = now()
    if len(line) != 2 or not re.fullmatch(r"[0-9a-f]{40}", line[0]):
        raise Refusal("the public main cannot be read")
    main = line[0]
    git(clone, "fetch", "-q", "--no-tags", url, "refs/heads/main")
    git(clone, "cat-file", "-e", main + "^{commit}")
    if main != freeze:
        raise Refusal("the public main is not the freeze commit: `test` allows only the addendum and the salt after it")
    if git(clone, "log", "--full-history", "--format=%H", main, "--", MANIFEST).split() != [freeze]:
        raise Refusal("the freeze commit is not the only commit that touches the manifest")
    manifest = json.loads(git(clone, "show", f"{freeze}:{MANIFEST}"))
    if manifest.get("core_sha256") != core:
        raise Refusal("the core hash is not that of the manifest in the freeze commit")
    if manifest.get("purpose") != "TESARON v0.8 study run":
        raise Refusal("the manifest in the freeze commit does not have the purpose of the study")
    if datetime.fromisoformat(git(clone, "show", "-s", "--format=%cI", freeze).strip()) >= seen:
        raise Refusal("the date of the freeze commit is not before now: check the clock")
    return {"freeze_commit": freeze, "core_sha256": core, "freeze_commit_is_ancestor": True, "drawn_by": f"Independent session, task {task}",
            "method": "python secrets.token_hex(32)", "salt_digest_rule": "SHA-256 of the 64 characters, ASCII, no line end",
            "remote_main_seen": main, "remote_main_seen_utc": seen.strftime(FORM)}


def digest_of(salt: str) -> str:
    return hashlib.sha256(salt.encode("ascii")).hexdigest()


def read(path) -> str:
    """The digest of a whole record; Refusal otherwise."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        doc = json.loads(data.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise Refusal(f"no whole record ({type(exc).__name__})") from exc
    if not isinstance(doc, dict) or record_bytes(doc) != data or not re.fullmatch(r"[0-9a-f]{64}", str(doc.get("salt"))):
        raise Refusal("no whole record")
    return digest_of(doc["salt"])


def draw(clone, url, freeze, core, task, out) -> tuple:
    """(the digest of the drawn salt, whether the disk confirmed the record)."""
    side, made, handles = str(out) + ".sha256", [], []
    mark = os.path.join(git(clone, "rev-parse", "--absolute-git-dir").strip(), f"tesaron-v08-salt-{freeze[:40]}")
    try:
        for path in (out, side):
            handles.append(open(path, "xb"))
            made.append(path)
        doc = facts(clone, url, freeze, core, task)
        length = len(record_bytes({**doc, "salt": "0" * 64, "drawn_utc": now().strftime(FORM)}))
        for fh, n in zip(handles, (length, 65)):  # the room on the disk, before the draw; the mark is no JSON
            fh.write(b"UNFINISHED DRAW".ljust(n - 1) + b"\n")
            fh.flush()
            os.fsync(fh.fileno())
        while not (at := now().strftime(FORM)) > doc["remote_main_seen_utc"]:
            time.sleep(0.001)
        if not TIME.fullmatch(at) or not TIME.fullmatch(doc["remote_main_seen_utc"]):
            raise Refusal("the record would not have the form that `test` demands")
        with open(mark, "xb") as fh:  # one draw for one freeze in this clone
            os.fsync(fh.fileno())
    except BaseException as exc:
        for fh in handles:
            fh.close()
        for path in made:
            os.unlink(path)
        if isinstance(exc, (Refusal, KeyboardInterrupt)):
            raise
        raise Refusal(f"{type(exc).__name__}: {exc}") from exc
    salt = secrets.token_hex(32)  # once; from here on nothing refuses
    data = record_bytes({**doc, "salt": salt, "drawn_utc": at})
    confirmed = all([_put(fh, body) for fh, body in zip(handles, (data, (hashlib.sha256(data).hexdigest() + "\n").encode("ascii")))])
    for path in made:
        try:
            os.chmod(path, stat.S_IREAD)
        except OSError:
            confirmed = False
    try:
        whole = read(out) == digest_of(salt)
    except Refusal:
        whole = False
    if not whole:
        raise SystemExit("THE SALT WAS DRAWN AND ITS RECORD IS NOT WHOLE: keep everything, draw nothing, tell the author")
    return digest_of(salt), confirmed


def _put(fh, body: bytes) -> bool:
    """Writes `body` over the reserved bytes; True only if the disk confirmed it."""
    done = False
    for pause in (0, 2, 3, 5):
        time.sleep(pause)
        try:
            fh.seek(0)
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
            done = True
            break
        except OSError as exc:
            print(f"the write failed ({type(exc).__name__}), it is tried again", file=sys.stderr)
    try:
        fh.close()
    except OSError:
        done = False
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Draws the salt of Tesaron v0.8 once (PREREG v0.8 section 8 step 2).")
    for name in ("clone", "freeze-commit", "core", "task", "out", "read"):
        ap.add_argument("--" + name)
    ap.add_argument("--url", default=URL, help="another address, for the rehearsal only")
    a = ap.parse_args(argv)
    needed = (a.clone, a.freeze_commit, a.core, a.task, a.out)
    if (a.read is None) == (None in needed) or (a.read is not None and any(v is not None for v in needed)):
        ap.error("either --read alone, or all of --clone, --freeze-commit, --core, --task and --out")
    try:
        digest, confirmed = (read(a.read), True) if a.read is not None else draw(a.clone, a.url, a.freeze_commit, a.core, a.task, a.out)
    except Refusal as exc:
        print(f"refusing, nothing was drawn: {exc}", file=sys.stderr)
        return 3
    print(f"salt digest {digest}")
    if not confirmed:
        print("DRAWN, but the disk did not confirm the write: copy the record to another disk, then tell the author", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
