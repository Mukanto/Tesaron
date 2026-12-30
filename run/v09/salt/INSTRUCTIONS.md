# Request to the Independent session: the draw of the salt of Tesaron v0.9 (PREREG v0.9 §8, step 2)

This is the real draw. There is exactly one, and no second one for any reason. You do it yourself, without a subagent, with the program of the rehearsal `tesaron_v09_salt_rehearsal`, unchanged.

| Item | Value |
|---|---|
| Task folder | `E:\Independent\tasks\tesaron_v09_salt`; you write only under `out\` and `scratch\` |
| Program | `salt_draw_v09.py` in the task folder, SHA-256 `90874fd85a70beaa1a157a791bc76217f92be5fecaaa50847140ba0e4afb94f7` |
| Python | `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B` |
| Public repository | `https://github.com/Mukanto/Tesaron.git` (the program's default; do not give `--url`) |
| Freeze commit | `962b74ae9c7fc4ed68ada62114bb7b0a7c9a5819` |
| Core hash | `241647491d1e12d4f1fffd87372818f2be496b9ab07f6255f9173a055c142ce0` |
| Public tests | run `52538047870`, `https://github.com/Mukanto/Tesaron/actions/runs/52538047870` |

**The author's approval** (2026-12-30): "Salt çekilişini, hazırlık temizse asıl koşuyu ve tekrarını zincir olarak onaylıyorum". A condition of mine is that every job of the run above has ended green (`success`; the manual job `reproduce-v05` is `skipped`). See it for yourself on the public page or with `gh api repos/Mukanto/Tesaron/actions/runs/52538047870/jobs` before anything else. If one job is red or still running, draw nothing and answer with what you see.

## The draw
1. The public tests, as above, and the clock: compare the time of this computer with the `Date` line of two public servers. If they differ by more than 10 seconds, draw nothing and answer with what you see. Write the names, the conclusions and the time of your reading into `out\BEFORE.md`.
2. The SHA-256 of the program.
3. One fresh clone of the public repository in `scratch\clone`, no worktree. See for yourself that `main` is the freeze commit and that `core_sha256` in `prereg/v09/FREEZE_v0.9.json` is the value above.
4. Call the program once: `--clone scratch\clone --freeze-commit … --core … --task tesaron_v09_salt --out out\SALT_RECORD.json` (absolute paths).
5. Exit status 0: answer with the line `salt digest …` and the exit status. Give neither the salt, nor the record, nor the SHA-256 of the record.

## If it does not end with 0
- **Exit 3, "refusing, nothing was drawn":** this holds only for the call that draws, never for `--read`: on a record that still holds the mark UNFINISHED DRAW, `--read` prints the same words although a salt may have been drawn. After such a refusal of the draw, answer with the message; do not call it again before the designer answers.
- **Exit 2:** the command line was wrong and nothing was drawn. Correct it and call again.
- **Exit 4:** the salt is drawn and the record is whole, but the disk did not confirm. Copy the record to another place under `out\`, then answer with the digest.
- **Anything else (also 1), an interruption, or "THE SALT WAS DRAWN AND ITS RECORD IS NOT WHOLE":** never read it as "nothing was drawn". Leave every file as it is, do not call the program again, do not make a new clone. Answer with what you see, without the salt. The author decides.

## The release (after my second message)
Read the public repository yourself: `main` holds the freeze commit, and the digest in the section "## Digests of the salt and of the plan (addendum)" of `prereg/v09/FREEZE_RECORD.md` is that of your salt. Write the commit id and the time into `out\RELEASE_CHECK.md`. Only then put a copy of the record at `out\release\SALT_RECORD.json` and answer with its SHA-256. The salt itself never stands in a message.
