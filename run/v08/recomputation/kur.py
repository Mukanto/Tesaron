"""kur.py REPO RUN TASK [prova]: makes the task folder of the recomputation from the frozen texts and the records of the run.
The tables of the twenty pairs come from the second generator and must have the SHA-256 that stand in the records."""
import hashlib, json, shutil, sys
from pathlib import Path
REPO, RUN, TASK = map(Path, sys.argv[1:4]); PROVA = sys.argv[4:] == ["prova"]
HERE = Path(__file__).parent
sys.path[:0] = [str(REPO / "v08"), str(REPO / "v07")]; sys.path.append(str(REPO))
from second import generator
from evaluation import critical, study
from studyrun import schedule
plan = json.loads((RUN / "PLAN.json").read_text(encoding="utf-8"))
assert plan["mod"] == (schedule.REHEARSAL_MODE if PROVA else schedule.STUDY_MODE), plan["mod"]
assert not TASK.exists(); (TASK / "inputs/part1_tables").mkdir(parents=True); (TASK / "output/code").mkdir(parents=True)
for a, b in ((REPO / "prereg/PREREG_v0.8.md", "PREREG_v0.8.md"), (REPO / "prereg/v08/ESTIMATORS.md", "ESTIMATORS.md"), (REPO / "prereg/v07/WORLD_SPEC.md", "WORLD_SPEC.md"),
             (REPO / "prereg/v07/background/WORLD_SPEC_draft1.md", "WORLD_SPEC_draft1.md"),
             (HERE / "INSTRUCTIONS.md", "INSTRUCTIONS.md")):
    shutil.copyfile(a, TASK / b)
rows = [{"alpha": a, "df": d, "hex": critical.TABLE[a, d], "value": repr(float.fromhex(critical.TABLE[a, d]))} for a, d in sorted(critical.TABLE)]
(TASK / "inputs/critical_values.json").write_text(json.dumps(rows, indent=0), encoding="utf-8", newline="\n")
n = 0
for i in range(0, 1000, 50):
    seed = int(plan["seeds"][i]); rec = json.loads((RUN / "kayit" / study.record_name(i)).read_text(encoding="utf-8"))
    made = generator.n1_tables(seed, schedule.REHEARSAL_NAMESPACE, schedule.REHEARSAL_PREFIX, 2, 40) if PROVA else generator.tables(seed, "study", "", 2, 40)
    for w in "AB":
        d = TASK / f"inputs/part1_tables/pair_{i:04d}/{w}"; d.mkdir(parents=True)
        for name, data in made[w].items():
            assert hashlib.sha256(data).hexdigest() == rec["tables_sha256"][w][name], (i, w, name)
            (d / name).write_bytes(data); n += 1
shutil.copytree(RUN / "kayit", TASK / "inputs/part2_records")
print("tables", n, "records", len(list((TASK / "inputs/part2_records").iterdir())), "files outside inputs:", sorted(p.name for p in TASK.iterdir()))
