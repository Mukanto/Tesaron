# tesaron_v09_salt: checks before the draw

Written before the call of the program. Done by the Independent session itself.

## 1. Public tests
Read with `gh api repos/Mukanto/Tesaron/actions/runs/52538047870/jobs` at 2026-12-30T01:31:31Z to 01:31:37Z.

Run 52538047870, workflow `tests`, event push, branch `main`, attempt 1, commit 962b74ae9c7fc4ed68ada62114bb7b0a7c9a5819: completed,
`success`; created 2026-12-29T14:09:50Z. It is the only run of this commit.

| Job | Conclusion | Completed (GitHub) |
|---|---|---|
| v0.9 code, ubuntu-24.04 | success | 2026-12-29T14:19:32Z |
| v0.9 code, windows-latest | success | 2026-12-29T14:22:47Z |
| v0.8 code, ubuntu-24.04 | success | 2026-12-29T14:24:39Z |
| v0.8 code, windows-latest | success | 2026-12-29T14:28:34Z |
| v0.7 code, ubuntu-24.04 | success | 2026-12-29T14:31:52Z |
| v0.7 code, windows-latest | success | 2026-12-29T14:28:38Z |
| v0.5 environment, ubuntu-24.04 | success | 2026-12-29T15:09:57Z |
| v0.5 environment, windows-latest | success | 2026-12-29T15:37:09Z |
| Python 3.12, ubuntu-latest, newest NumPy | success | 2026-12-29T14:34:04Z |
| Python 3.12, windows-latest, newest NumPy | success | 2026-12-29T14:59:36Z |
| Python 3.13, ubuntu-latest, newest NumPy | success | 2026-12-29T14:35:28Z |
| Python 3.13, windows-latest, newest NumPy | success | 2026-12-29T14:53:18Z |
| Python 3.14, ubuntu-latest, newest NumPy | success | 2026-12-29T14:48:48Z |
| Python 3.14, windows-latest, newest NumPy | success | 2026-12-29T14:44:48Z |
| Reproduce v0.5 on Linux (the manual job) | skipped | 2026-12-29T14:09:51Z |

Fourteen jobs `success`, the manual job `skipped`: the condition is met.

## 2. Clock

| Server | Its Date header | UTC of this machine at the same moment |
|---|---|---|
| www.cloudflare.com | 01:31:30 | 01:31:30 |
| www.google.com | 01:31:30 | 01:31:30 to 01:31:31 |
| github.com | 01:31:21 | 01:31:31 |

The clock agrees with Cloudflare and Google to within one second. The answer of github.com was ten seconds old, probably from a cache;
it does not exceed the limit of ten seconds either.

## 3. Program
SHA-256 of `salt_draw_v09.py`: 90874fd85a70beaa1a157a791bc76217f92be5fecaaa50847140ba0e4afb94f7, the value of the instructions and the
file of the rehearsal.

## 4. Freeze commit (2026-12-30T01:31:49Z)
* One fresh full clone in `scratch\clone`, no worktree, no mark of an earlier draw.
* HEAD and `origin/main` are 962b74ae9c7fc4ed68ada62114bb7b0a7c9a5819, the only commit that touches `prereg/v09/FREEZE_v0.9.json`.
  Its date is 2026-12-29T14:09:44Z, six seconds before GitHub created the run.
* `core_sha256` in the manifest: 241647491d1e12d4f1fffd87372818f2be496b9ab07f6255f9173a055c142ce0, the value of the instructions.
  `purpose`: "TESARON v0.9 study run", as the program demands.
* PREREG v0.9 §8: `secrets.token_hex(32)` once, the digest over the 64 characters without a line end. The program does the same.

The program is called once after this file was written.
