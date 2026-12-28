# Request to the Independent session: the draw of the salt of Tesaron v0.8 (PREREG v0.8 §8, step 2)

This is the real draw. There is exactly one, and no second one for any reason. You do it yourself, without a subagent, with the program of the rehearsal `tesaron_v08_salt_rehearsal`, unchanged.

| Item | Value |
|---|---|
| Task folder | `E:\Independent\tasks\tesaron_v08_salt`; you write only under `out\` and `scratch\` |
| Program | `salt_draw_v08.py` in the task folder, SHA-256 `bb8356aec25ff2ca430cba244e4d34df8b579501c0240e99662afa3334f1129d` |
| Python | `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe -B` |
| Public repository | `https://github.com/Mukanto/Tesaron.git` (the program's default; do not give `--url`) |
| Freeze commit | `744daae011d7645c86392ffe1bb7fa30f6dbcd4d` |
| Core hash | `cd9ff2591487dddf5bbddd60bb16d7cda2537f4ce83f043c1ddb15305fba1b70` |
| Public tests | run `52324154428`, `https://github.com/Mukanto/Tesaron/actions/runs/52324154428` |

**The author's approval** (2026-12-28): "GitHub testleri temizse salt çekilişini zincir olarak onaylıyorum". The condition is that every job of the run above has ended green (`success`; the manual job `reproduce-v05` is `skipped`). See it for yourself on the public page or with `gh api repos/Mukanto/Tesaron/actions/runs/52324154428/jobs` before anything else. If one job is red or still running, draw nothing and answer with what you see.

## The draw
1. The public tests, as above. Write the names, the conclusions and the time of your reading into `out\BEFORE.md`.
2. The SHA-256 of the program.
3. One fresh clone of the public repository in `scratch\clone`, no worktree. See for yourself that `main` is the freeze commit and that `core_sha256` in `prereg/v08/FREEZE_v0.8.json` is the value above.
4. Call the program once: `--clone scratch\clone --freeze-commit … --core … --task tesaron_v08_salt --out out\SALT_RECORD.json` (absolute paths).
5. Exit status 0: answer with the line `salt digest …` and the exit status. Give neither the salt, nor the record, nor the SHA-256 of the record.

## If it does not end with 0
- **Exit 3, "refusing, nothing was drawn":** answer with the message; do not call it again before the designer answers.
- **Exit 2:** the command line was wrong and nothing was drawn. Correct it and call again.
- **Exit 4:** the salt is drawn and the record is whole, but the disk did not confirm. Copy the record to another place under `out\`, then answer with the digest.
- **Anything else (also 1), an interruption, or "THE SALT WAS DRAWN AND ITS RECORD IS NOT WHOLE":** never read it as "nothing was drawn". Leave every file as it is, do not call the program again, do not make a new clone. Answer with what you see, without the salt. The author decides.

## The release (after my second message)
Read the public repository yourself: `main` holds the freeze commit, and the digest in the section "## Digests of the salt and of the plan (addendum)" of `prereg/v08/FREEZE_RECORD.md` is that of your salt. Write the commit id and the time into `out\RELEASE_CHECK.md`. Only then put a copy of the record at `out\release\SALT_RECORD.json` and answer with its SHA-256. The salt itself never stands in a message.
