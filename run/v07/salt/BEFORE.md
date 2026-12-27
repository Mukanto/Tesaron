# Before the draw of the salt, Tesaron v0.7

Written by the Independent session (`a71798d5-242f-493a-98a1-30f26a5afe1d`), without a subagent, before the program was called.

## The public tests

Read with `gh api` from 2026-12-27T16:11:13Z to 16:11:15Z: run `52126451017` of `Mukanto/Tesaron` (`tests`, `.github/workflows/tests.yml`, push to `main`, attempt 1), commit
`0d02cbd90889276618511b00526cf147f4ba1bd5`: status `completed`, conclusion `success`. It is the only run of this commit. All 11 jobs are `completed`:

| Job | Conclusion |
|---|---|
| v0.7 code, ubuntu-24.04 | success |
| v0.7 code, windows-latest | success |
| v0.5 environment, ubuntu-24.04 | success |
| v0.5 environment, windows-latest | success |
| Python 3.12, ubuntu-latest, newest NumPy | success |
| Python 3.12, windows-latest, newest NumPy | success |
| Python 3.13, ubuntu-latest, newest NumPy | success |
| Python 3.13, windows-latest, newest NumPy | success |
| Python 3.14, ubuntu-latest, newest NumPy | success |
| Python 3.14, windows-latest, newest NumPy | success |
| Reproduce v0.5 on Linux (job `reproduce-v05`, manual only) | skipped |

The condition of the author's approval is met: ten jobs `success`, the manual job `skipped`.

## Program and repository

- SHA-256 of `salt_draw_v07.py`: `56306e07a9ae2dfb2b54bbee7be1dbb7e3c6c4df7cb938cd8414b7eeed1a8151`, as given and as in the rehearsal.
- One fresh, full clone in `scratch\clone`, no other worktree, no mark of a draw in it.
- `main` is `0d02cbd90889276618511b00526cf147f4ba1bd5`, the freeze commit, and the only commit that touches `prereg/v07/FREEZE_v0.7.json`.
- In that manifest `core_sha256` is `2b37ff4bb061d3680c37088b5664c287be67f3fa19b85c521a6da4e7c7a9ec51`, as given, and `purpose` is `TESARON-V07-STUDY`.
- PREREG v0.7 §8 steps 2 and 4: one draw with `secrets.token_hex(32)`; the digest is the SHA-256 of the 64 characters without a line end. The program does this.
