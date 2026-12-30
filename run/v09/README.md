# run/v09

The run of Tesaron v0.9 on 2026-12-30, everything PREREG v0.9 §8 (step 8) names. The report is [`REPORT_v0.9.md`](../../REPORT_v0.9.md); its §10 says how to compute pairs again.

| Path | What |
|---|---|
| `run-1fdfd358/` | the run as the driver wrote it: `PLAN.json` (salt, 1,000 pair seeds, code hashes), `kayit/` (one record for each pair), `RESULT.json` (all results), `REPORT.txt` (the printed verdict and tables, Turkish), `sure/` (running times), `LISTING.json` (hashes of the rest). The name is the start of the SHA-256 of `PLAN.json` |
| `salt/` | the record of the one draw, the instructions and the program of the Independent session, its checks before the draw and before the release, and its notes on the rehearsal with a made-up repository |
| `records/` | `run.sha256` and `repetition.sha256`: the hashes of every file of the run and of its repetition, without the running times. They differ in `LISTING.json`, which lists the running times, and in `REPETITION.json`, which only the repetition has. The logs, the start scripts and the comparison of the clock |
| `recomputation/` | the independent recomputation: `INSTRUCTIONS.md` as the agent received it, `critical_values.json`, `part1_tables/` (20 pairs), `agent/` (its results, notes and programs), `independent/` (order, start message, register and transcript check), `OLCUT.md` (criteria of the comparison, Turkish), `kur.py` and `karsilastir.py` (the programs that made its folder and compared its results) |
| `checks/` | the designer's recount of the two tests, the output of the comparison, and twelve pairs computed from their seeds with the designer's own programs, which stand in [`../../prereg/v09/evidence/programs/`](../../prereg/v09/evidence/programs/) |
| `report_review/` | the reading of the report by GPT-6.3 Astra before publication (`review.md`) and the answers (`answers.md`, Turkish). The review speaks of draft 1 |

- **The records the agent received** were copies of `run-1fdfd358/kayit/`; they are not stored twice.
- **Line ends:** in `checks/`, `records/` and the two files `selftest_*.json` of `agent/scratch/` they were changed from Windows to Unix form for the repository. The hashes of these two in `independent/OUTPUT.sha256` are those before the change.
- **The criteria in short** (`OLCUT.md`): exact equality of all fractions and decisions; the learned degrees to 10⁻⁸, t and p to a relative 10⁻⁸; a difference in M and its components alone is accepted and reported; every other difference is traced to the place where it starts. They were written down after the designer had seen the result (report, §8).
- Paths such as `E:\Independent\tasks\...` are folders of the author's machine and no part of the repository.
