"""Writes exploration_records.json from the records of the exploration (python -B make_records_fixture.py RECORDS_DIR).

Taken from a record: its identity, the learned degrees of s12, s13 and s14, the steps of S-14 and the numbers of
checks, with the SHA-256 of the record file. No value of a pair and nothing of the truth is taken.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

INDICES = (*range(20), 387)  # 387: the slowest pair of the exploration
TAKEN = ("index", "namespace", "prefix", "g", "J", "steps", "checks")


def main(directory: Path) -> None:
    records = []
    for index in INDICES:
        data = (directory / f"pair_{index:04d}.json").read_bytes()
        record = json.loads(data.decode("utf-8"))
        entry = {key: record[key] for key in TAKEN}
        entry["degrees"] = {name: record["degrees"][name] for name in ("s12", "s13", "s14")}
        entry["record_sha256"] = hashlib.sha256(data).hexdigest()
        records.append(entry)
    lines = ",\n".join(json.dumps(r, sort_keys=True, separators=(",", ":")) for r in records)
    (Path(__file__).resolve().parent / "exploration_records.json").write_bytes(f"[\n{lines}\n]\n".encode("utf-8"))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
