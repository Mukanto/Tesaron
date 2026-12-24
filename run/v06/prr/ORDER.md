# Request to the Independent session: the post-run recomputation (PRR) of Tesaron v0.6 (PREREG v0.6 §6.1, §8 step 13, points 1 to 6)

You carry this out yourself; the PRR agent and, only for a disagreement, the resolution agent are the only subagents. The binding text is the frozen
`prereg/PREREG_v0.6.md` (§6.1; §8 step 13; §9, "The closing rules"). Where this order and that text differ, follow the text and tell me.
**The agent must stay blind:** never give it this folder, the clone, a number of the run or the existence of a result. The results are public since 20:31 today.

| Name | Value |
|---|---|
| `CHECK` | `E:\Independent\tasks\tesaron_v06_prr_check` (this folder; you write here) |
| `TASK` | `E:\Independent\tasks\tesaron_v06_prr` (the agent's folder; it does not exist yet) |
| `CLONE` | `CHECK\clone`, your own clone of `https://github.com/Mukanto/Tesaron.git` |
| Results commit | `861591b68b4cafdb2761a496df14a2dc06b66255` |
| Freeze commit | `48e0037a58a9733eaaa35303c35733f668d4857f` |
| `RUN` | `CLONE\run\v06\run-5cfa967cd6d57d6c` |
| `H_RES`, `H_INP` | the SHA-256 of `RESULTS.json` and of `F3_INPUTS/MANIFEST.json`, **from your own** `tesaron_v06_receipt\out\NOTES.md` |
| `PY` | `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B`, with `PYTHONDONTWRITEBYTECODE=1` |

## 1. The material
1. Clone, check out the results commit, and check: the SHA-256 of `RUN\RUN_MANIFEST.json` is the one you received; `H_RES` and `H_INP` are its entries and the
   hashes of the two files in the clone; between the freeze commit and this commit no file under `audit/`, `tesaron/` or `prereg/PREREG_v0.6.md` differs.
2. `PY CHECK\inputs_check.py RUN\F3_INPUTS H_INP` (SHA-256 of this script: `0c8ac5fbc7ee225e11515e1c4e110aca39f8c6cc09c18c8431ddc675147251f3`). It must end with 0.
3. `PY CLONE\audit\v06\f3\check_inputs.py RUN\F3_INPUTS --out CHECK\INPUT_CHECK_1.json`, before any agent. If it reports a failure or its exit status is not 0,
   run it once more (`INPUT_CHECK_2.json`), start no agent and tell me.
4. Make `TASK` with exactly: `INSTRUCTIONS_F3.md` and `OUTPUT_SCHEMA.json` (from `CLONE\audit\v06\f3`), `PREREG_v0.6.md` (from `CLONE\prereg`) and `inputs\`
   (a copy of `RUN\F3_INPUTS`, read-only). Run step 2 on `TASK\inputs`.

## 2. The PRR agent
1. **Before the start,** add a line to `CHECK\AGENTS.md`: the role, the task folder, the time (UTC).
2. Start one new general-purpose subagent, model opus, as in the rehearsals, with the text of `CHECK\MESSAGE.txt` as its whole prompt, word for word.
   If a usage limit stops it, resume the same agent and note it.
3. When it has finished: `inputs_check.py` on `TASK\inputs` again. Then **the format round** (§6.1; the message and the call stand in §9, "The format check"):
   copy its `PRR_RESULT.json` alone into `CHECK\format_1\`, and call `compare.py` with the reference
   `CLONE\prereg\v06\reviews\FORMAT_CHECK_REFERENCE_SYNTHETIC.json` (SHA-256 `8314df72abede3e29c63067cf5ecb200f9188dbe0b3bc0c216ba5dfd3a7554de`).
   Read only `prr_attempts[0].prr_result` of that report (`valid`, `json_error`, `schema_errors`). The call ends with a status other than 0 by its design (for a valid file
   it was 4 in my trial on the rehearsal package), and the rest of the report compares with synthetic data: neither says anything. At most three corrections, by the same agent. Keep every version.
4. No result, or none that validates after that: an incomplete PRR. Tell me before a further agent starts (at most two more, each in a new folder and with a line in the register).
5. Read its `NOTES.md`. **If it names a difference between the instructions and the PREREG, stop here and send me that passage:** the author decides before
   `compare.py` is run. If it names none, say so in your record and go on.

## 3. The comparison
1. `PY CLONE\audit\v06\f3\compare.py --run RUN\RESULTS.json --run-sha256 H_RES --prr-attempt TASK\output --input-check-report CHECK\INPUT_CHECK_1.json --out CHECK\COMPARE_1.json`.
   Never `--lock` or `--schema`. Exit status 3 means refused: tell me the line.
2. **No disagreement and nothing pending:** go to 4.
3. **A disagreement:** the resolution agent, once, in `E:\Independent\tasks\tesaron_v06_prr_resolution`, made and started exactly as above (the same message with this
   folder; its own line in the register before the start; the inputs before and after; the format round; its notes). Then `compare.py` again with `--resolution-agent`
   (`COMPARE_2.json`). Objections, a presence that is "undetermined" and failed identities: follow §6.1 to the letter, and tell me.

## 4. The final record
Write `CHECK\FINAL_RECORD.md` by the rule of §8 step 13, point 6: *Confirmed*, *Withdrawn* and *Open*, each with its list or "none"; the exit status and the hash of every
report; every line of the register; every version of an agent's file; what you saw in the transcript about the rules of its folder (reads outside it, network, git, search).
The reports of `compare.py` are not changed.

Then answer: the exit status of each tool, the status line and the three lists, whether the notes name a difference, the agent ids, this session's id and the
SHA-256 of `FINAL_RECORD.md` and of the last `COMPARE` report. Keep both folders as they are.
