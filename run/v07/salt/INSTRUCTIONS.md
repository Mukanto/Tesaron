# Request to the Independent session: the draw of the salt of Tesaron v0.7 (PREREG v0.7 §8, step 2)

This is the real draw. There is exactly one, and no second one for any reason. You do it yourself, without a subagent, with the program of the rehearsal `tesaron_v07_salt_rehearsal`, unchanged.

| Item | Value |
|---|---|
| Task folder | `E:\Independent\tasks\tesaron_v07_salt`; you write only under `out\` and `scratch\` |
| Program | `salt_draw_v07.py` in the task folder, SHA-256 `56306e07a9ae2dfb2b54bbee7be1dbb7e3c6c4df7cb938cd8414b7eeed1a8151` |
| Python | `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B` |
| Public repository | `https://github.com/Mukanto/Tesaron.git` (the program's default; do not give `--url`) |
| Freeze commit | `0d02cbd90889276618511b00526cf147f4ba1bd5` |
| Core hash | `2b37ff4bb061d3680c37088b5664c287be67f3fa19b85c521a6da4e7c7a9ec51` |
| Public tests | run `52126451017`, `https://github.com/Mukanto/Tesaron/actions/runs/52126451017` |

**The author's approval** (2026-12-27): "GitHub testleri temizse salt çekilişini zincir olarak onaylıyorum". The condition is that every job of the run above has ended green (`success`; the manual job `reproduce-v05` is `skipped`). See it for yourself on the public page or with `gh api repos/Mukanto/Tesaron/actions/runs/52126451017/jobs` before anything else. If one job is red or still running, draw nothing and answer with what you see.

## The draw
1. The public tests, as above. Write the names, the conclusions and the time of your reading into `out\BEFORE.md`.
2. The SHA-256 of the program.
3. One fresh clone of the public repository in `scratch\clone`, no worktree. See for yourself that `main` is the freeze commit and that `core_sha256` in `prereg/v07/FREEZE_v0.7.json` is the value above.
4. Call the program once: `--clone scratch\clone --freeze-commit … --core … --task tesaron_v07_salt --out out\SALT_RECORD.json` (absolute paths).
5. Exit status 0: answer with the line `salt digest …` and the exit status. Give neither the salt, nor the record, nor the SHA-256 of the record.

## If it does not end with 0
- **Exit 3, "refusing, nothing was drawn":** answer with the message; do not call it again before the designer answers.
- **Exit 2:** the command line was wrong and nothing was drawn. Correct it and call again.
- **Exit 4:** the salt is drawn and the record is whole, but the disk did not confirm. Copy the record to another place under `out\`, then answer with the digest.
- **Anything else (also 1), an interruption, or "THE SALT WAS DRAWN AND ITS RECORD IS NOT WHOLE":** never read it as "nothing was drawn". Leave every file as it is, do not call the program again, do not make a new clone. Answer with what you see, without the salt. The author decides.

## The release (after my second message)
Read the public repository yourself: `main` holds the freeze commit, and the digest in the section "## Digests of the salt and of the plan (addendum)" of `prereg/v07/FREEZE_RECORD.md` is that of your salt. Write the commit id and the time into `out\RELEASE_CHECK.md`. Only then put a copy of the record at `out\release\SALT_RECORD.json` and answer with its SHA-256. The salt itself never stands in a message.
