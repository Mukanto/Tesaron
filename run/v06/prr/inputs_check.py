"""Compares every file of an agent's inputs folder with the run's (PREREG 6.1, "What the comparison rests on"). Standard library only.
Usage: inputs_check.py INPUTS SHA256-OF-MANIFEST.json   (the hash is the entry of F3_INPUTS/MANIFEST.json in the run manifest)
Exit status 0: the same files, each with its recorded hash. 1: a difference. Writes nothing."""
import hashlib, json, pathlib, sys
folder, expected = pathlib.Path(sys.argv[1]), sys.argv[2]; bad = []
have = {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob("*") if p.is_file()}
if have.get("MANIFEST.json") != expected: bad.append("MANIFEST.json has another hash or is missing")
else:
    listed = {k: v for k, v in json.loads((folder / "MANIFEST.json").read_text(encoding="utf-8"))["files"].items()}
    bad += [f"missing: {n}" for n in sorted(set(listed) - set(have))] + [f"not listed: {n}" for n in sorted(set(have) - set(listed) - {"MANIFEST.json"})]
    bad += [f"another hash: {n}" for n in sorted(set(listed) & set(have)) if listed[n] != have[n]]
print(*(bad or [f"the same: {len(have)} files"]), sep="\n"); sys.exit(1 if bad else 0)
