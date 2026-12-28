# run/v08

The run of Tesaron v0.8 on 2026-12-28, everything PREREG v0.8 §8 (step 8) names. The report is [`REPORT_v0.8.md`](../../REPORT_v0.8.md); its §10 says how to compute pairs again.

| Path | What |
|---|---|
| `run-7aa48276/` | the run as the driver wrote it: `PLAN.json` (salt, 1,000 pair seeds, code hashes), `kayit/` (one record for each pair), `RESULT.json` (all results), `REPORT.txt` (the printed verdict and tables, Turkish), `sure/` (running times), `LISTING.json` (hashes of the rest). The name is the start of the SHA-256 of `PLAN.json` |
| `salt/` | the record of the one draw, the instructions and the program of the Independent session, its checks before the draw (with the clock error) and before the release |
| `records/` | `run.sha256` and `repetition.sha256`: the hashes of every file of the run and of its repetition, without the running times. They differ in `LISTING.json`, which lists the running times, and in `REPETITION.json`, which only the repetition has. The logs and the start script |
| `recomputation/` | the independent recomputation: `INSTRUCTIONS.md` as the agent received it, `critical_values.json`, `part1_tables/` (20 pairs), `agent/` (its results, notes and programs), `independent/` (order, start message, register and transcript check), `OLCUT.md` (criteria of the comparison, written before the run, Turkish), `kur.py` and `karsilastir.py` (the programs that made its folder and compared its results) |
| `checks/` | the designer's recount of the four tests, the output of the comparison, and the comparison of 100 pairs under two numerical kernels |
| `report_review/` | the reading of the report by GPT-6.3 Astra before publication (`review.md`) and the answers (`answers.md`, Turkish). The review speaks of draft 1; the passage on the public tests in §7 of the report was added after it |

- **The records the agent received** were copies of `run-7aa48276/kayit/`; they are not stored twice.
- **Line ends:** in `checks/`, `records/` and two files of `agent/scratch/` they were changed from Windows to Unix form for the repository. The hashes of these two in `independent/OUTPUT.sha256` are those before the change.
- **The criteria in short** (`OLCUT.md`): exact equality of all fractions and decisions; the degrees of S-14 to 10⁻⁸, t and p to a relative 10⁻⁸; a difference in M that comes only from claims with a low membership is accepted and reported; every other difference is traced to the place where it starts.
- Paths such as `E:\Independent\tasks\...` are folders of the author's machine and no part of the repository.
