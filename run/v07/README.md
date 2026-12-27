# run/v07

The run of Tesaron v0.7 on 2026-12-27, everything PREREG v0.7 §8 (step 8) names. The report is [`REPORT_v0.7.md`](../../REPORT_v0.7.md); its §10 says how to compute pairs again.

| Path | What |
|---|---|
| `run-f1a76a10/` | the run as the driver wrote it: `PLAN.json` (salt, 1,000 pair seeds, code hashes), `kayit/` (one record for each pair), `SONUC.json` (all results), `RAPOR.txt` (the printed verdict and tables, Turkish), `sure/` (running times), `MANIFEST.json` (hashes of the rest). The name is the start of the SHA-256 of `PLAN.json` |
| `salt/` | the record of the one draw, the instructions and the program of the Independent session, its checks before the draw and before the release |
| `records/` | `run.sha256` and `repetition.sha256`: the hashes of every file of the run and of its repetition, without the running times. They differ in `MANIFEST.json` alone, which lists the running times. The logs and the start script |
| `recomputation/` | the independent recomputation: `INSTRUCTIONS.md` as the agent received it (`INSTRUCTIONS_first.md`: before a hint was removed), `critical_values.json`, `part1_tables/` (20 pairs), `agent/` (its results, notes and programs), `independent/` (order, start message, register and transcript check), `OLCUT.md` (criteria of the comparison, written before the run, Turkish), `kur.py` and `karsilastir.py` (the programs that made its folder and compared its results) |
| `checks/` | the designer's recount of the three tests, the check of the differences in M, and the output of the comparison |
| `report_review/` | the reading of the report by GPT-6.3 Astra before publication (`review.md`) and the answers (`answers.md`, Turkish). The review speaks of draft 2; its line numbers are those of the text it received |

- **The records the agent received** were copies of `run-f1a76a10/kayit/`; they are not stored twice.
- **Line ends:** in `checks/`, `records/` and three logs of the agent they were changed from Windows to Unix form for the repository. The hashes of these three logs in `independent/OUTPUT.sha256` are those before the change.
- **The criteria in short** (`OLCUT.md`): exact equality of all fractions and decisions; t and p to a relative 10⁻⁸; for every difference the place where it starts is found; a difference in M that comes only from the last digit of two memberships and leaves C4 unchanged is reported as rounding, not hidden.
- Paths such as `E:\Independent\tasks\...` are folders of the author's machine and no part of the repository.
