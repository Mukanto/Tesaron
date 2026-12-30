# Request to the Independent session: the independent recomputation of Tesaron v0.9 (PREREG v0.9 §8, step 7)

The author approved this step on 2026-12-30: "Bağımsız yeniden hesabı, temizse rapor taslağını ve Astra'nın onu sonuçlarıyla birlikte bir kez okumasını zincir olarak onaylıyorum". The study run and its repetition are finished and equal byte for byte. I have opened the result since then, and the author knows it; nothing in the two folders says what it is. Please do not ask me for it before your answer.

| Name | Value |
|---|---|
| `CHECK` | `E:\Independent\tasks\tesaron_v09_yeniden_hesap_check` (this folder; you write here) |
| `TASK` | `E:\Independent\tasks\tesaron_v09_yeniden_hesap` (the agent's folder, ready) |

**The agent must stay blind:** never give it this folder, the repository, the program, or a word about a result or about what is expected. It gets only `MESSAGE.txt`.

1. **Before the start:** check every file of `TASK` against `CHECK\FILES_BEFORE.sha256` (`sha256sum -c`, from inside `TASK`; there is no further file). Look at `INSTRUCTIONS.md` and `MESSAGE.txt`: if a sentence gives away or suggests an outcome, or if a program of the study lies in the folder, start nothing and tell me. Please do not evaluate the records yourself.
2. **Register:** a line in `CHECK\AGENTS.md` before the start: role, task folder, time (UTC).
3. **The agent:** one new general-purpose subagent, model opus, with the text of `CHECK\MESSAGE.txt` as its whole prompt, word for word. If a usage limit or an interruption stops it, resume the same agent and note it. Do not answer questions about the content beyond "decide by the texts and write down how you read them".
4. **When it has finished:** check the files of `FILES_BEFORE.sha256` again; write the SHA-256 of every file under `TASK\output` into `CHECK\OUTPUT.sha256`. Change nothing in `TASK`.
5. **Its transcript:** look for reads or searches outside `TASK` (other than the interpreter and its libraries), network, git, other agents; whether `inputs\part2_records` was opened, listed or read before `PAIRS.json` was finished; whether `PAIRS.json` was changed afterwards. Write what you find, with times, into `CHECK\TRANSCRIPT_CHECK.md`.
6. **If it does not finish, or its files are missing or malformed:** tell me before any further agent starts.

Then answer: the agent's id, its final message, the paths and hashes of its files, what the transcript check found. **State no number of the result and no verdict in the answer.** I compare its files with the run by the tolerances of PREREG v0.9 §8, step 7, which were frozen before the run; my program for it was written and tried on rehearsal data before the agent started.
