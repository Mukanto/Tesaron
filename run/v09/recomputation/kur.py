"""kur.py REPO RUN TASK [prova]: makes the task folder of the recomputation from the frozen texts and the records of the run.
The tables of the twenty pairs come from the second generator and must have the SHA-256 that stand in the records."""
import hashlib, json, shutil, sys
from pathlib import Path
REPO, RUN, TASK = map(Path, sys.argv[1:4]); PROVA = sys.argv[4:] == ["prova"]
HERE = Path(__file__).parent
sys.path.insert(0, str(REPO / "v09"))
import locate
from second import generator
from evaluation import critical, study
from course import record, schedule
assert Path(locate.REPOSITORY) == REPO.resolve(), locate.REPOSITORY
plan = json.loads((RUN / "PLAN.json").read_text(encoding="utf-8"))
assert plan["mod"] == (schedule.REHEARSAL_MODE if PROVA else schedule.STUDY_MODE), plan["mod"]
assert not TASK.exists(); (TASK / "inputs/part1_tables").mkdir(parents=True); (TASK / "output/code").mkdir(parents=True); (TASK / "output/scratch").mkdir()
P = REPO / "prereg"
for a, b in ((P / "PREREG_v0.9.md", "PREREG_v0.9.md"), (P / "v09/ESTIMATOR_S16F.md", "ESTIMATOR_S16F.md"), (P / "v09/ESTIMATORS.md", "ESTIMATORS_v0.9.md"), (P / "v08/ESTIMATORS.md", "ESTIMATORS_v0.8.md"),
             (P / "v07/WORLD_SPEC.md", "WORLD_SPEC.md"), (P / "v09/WORLD_SUPPLEMENT.md", "WORLD_SUPPLEMENT.md"), (HERE / "INSTRUCTIONS.md", "INSTRUCTIONS.md")):
    shutil.copyfile(a, TASK / b)
rows = [{"alpha": a, "df": d, "hex": critical.TABLE[a, d], "value": repr(float.fromhex(critical.TABLE[a, d]))} for a, d in sorted(critical.TABLE) if a == 0.04]
(TASK / "inputs/critical_values.json").write_text(json.dumps(rows, indent=0), encoding="utf-8", newline="\n")
n = 0
for i in range(0, 1000, 50):
    seed = int(plan["seeds"][i]); rec = json.loads((RUN / "kayit" / study.record_name(i)).read_text(encoding="utf-8"))
    made = record._second_tables(seed, PROVA); D = TASK / f"inputs/part1_tables/pair_{i:04d}"
    for w in "AB":
        (D / w).mkdir(parents=True)
        for name, data in made["on"][w].items():
            assert hashlib.sha256(data).hexdigest() == rec["tables_sha256"]["on"][w][name], (i, w, name)
            (D / w / name).write_bytes(data); n += 1
    data = made["private"]["pairs.tsv"]; assert hashlib.sha256(data).hexdigest() == rec["tables_sha256"]["private"]["pairs.tsv"], i
    (D / "pairs.tsv").write_bytes(data); n += 1
shutil.copytree(RUN / "kayit", TASK / "inputs/part2_records")
print("tables", n, "critical values", len(rows), "records", len(list((TASK / "inputs/part2_records").iterdir())), "in the folder:", sorted(p.name for p in TASK.iterdir()))
