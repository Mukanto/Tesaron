# run

The published outputs of the pre-registered runs. They are kept as the runners and the agents wrote them.

| Folder | Version | Start with |
|---|---|---|
| this folder, `outputs_input/`, `outputs_results/`, `f3_agent/`, `postrun_audit/` | v0.2 | [`RUN_RECORD.md`](RUN_RECORD.md), `VERDICTS.json`, [`REPORT_v0.2.md`](../REPORT_v0.2.md) |
| [`v03/`](v03/) | v0.3 | [`v03/RUN_RECORD.md`](v03/RUN_RECORD.md), `v03/VERDICTS.json`, [`REPORT_v0.3.md`](../REPORT_v0.3.md) |
| [`v05/`](v05/) | v0.5 | `v05/VERDICTS.json`, [`REPORT_v0.5.md`](../REPORT_v0.5.md) |
| [`v05_linux/`](v05_linux/) | v0.5 | [`v05_linux/COMPARE.json`](v05_linux/COMPARE.json): a rerun of the test step on Linux, compared with the original |
| [`v06/`](v06/) | v0.6 | [`REPORT.txt`](v06/run-5cfa967cd6d57d6c/REPORT.txt) of the run, [`REPORT_v0.6.md`](../REPORT_v0.6.md) |
| [`v07/`](v07/) | v0.7 | [`v07/README.md`](v07/README.md), [`RAPOR.txt`](v07/run-f1a76a10/RAPOR.txt) of the run (Turkish), [`REPORT_v0.7.md`](../REPORT_v0.7.md) |
| [`v08/`](v08/) | v0.8 | [`v08/README.md`](v08/README.md), [`REPORT.txt`](v08/run-7aa48276/REPORT.txt) of the run (Turkish), [`REPORT_v0.8.md`](../REPORT_v0.8.md) |
| [`v09/`](v09/) | v0.9 | [`v09/README.md`](v09/README.md), [`REPORT.txt`](v09/run-1fdfd358/REPORT.txt) of the run (Turkish), [`REPORT_v0.9.md`](../REPORT_v0.9.md) |

v0.4 had no run; its outputs are in [`prereg/v04/`](../prereg/v04/).

**v0.6 in detail**

| Path | What |
|---|---|
| `v06/run-5cfa967cd6d57d6c/` | the package of the one run: `RUN_MANIFEST.json` (hashes of the rest), `RESULTS.json`, `REPORT.txt`, `F3_INPUTS/` (all that is needed to recompute the numbers) and `RECEIPT.json` |
| `v06/SALT.json`, `v06/SALT_RECORD.json` | the salt and the record of its draw |
| `v06/RUN_LOG.jsonl`, `v06/RECEIPT_RECORD.json` | the log of the commands and the hash recorded before the results were read |
| [`v06/prr/`](v06/prr/) | the post-run recomputation by a separate agent, with its code |
| [`v06/postrun_audit/`](v06/postrun_audit/) | the blind post-run audit, with its code |
| `v06/highest_scored/`, `v06/records/` | the analysis of the highest-scored claims; further records, among them the log of `reproduce` |

In instructions and records of agents, paths such as `E:\Independent\tasks\...` are folders of the author's machine. They are not part of the repository.
