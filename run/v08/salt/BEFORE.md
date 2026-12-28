# tesaron_v08_salt: checks before the draw

Sections 1 to 4 were written before the clock of this machine was set right, section 5 after it. All of them were written before the draw.

## 1. Public tests

Read with `gh api repos/Mukanto/Tesaron/actions/runs/52324154428/jobs`. Time of the reading: 2026-12-28T13:38:36Z by the clock of
this machine, about 2026-12-28T16:38:36Z by the servers of GitHub (see 4).

Run 52324154428, workflow `tests`, event push, branch `main`, attempt 1, commit 744daae011d7645c86392ffe1bb7fa30f6dbcd4d:
completed, `success`. It is the only run of this commit.

| Job | Conclusion | Completed (GitHub) |
|---|---|---|
| v0.8 code, ubuntu-24.04 | success | 2026-12-28T15:27:47Z |
| v0.8 code, windows-latest | success | 2026-12-28T15:27:45Z |
| v0.7 code, ubuntu-24.04 | success | 2026-12-28T15:33:36Z |
| v0.7 code, windows-latest | success | 2026-12-28T15:42:22Z |
| v0.5 environment, ubuntu-24.04 | success | 2026-12-28T16:03:26Z |
| v0.5 environment, windows-latest | success | 2026-12-28T16:36:29Z |
| Python 3.12, ubuntu-latest, newest NumPy | success | 2026-12-28T15:50:14Z |
| Python 3.12, windows-latest, newest NumPy | success | 2026-12-28T16:02:08Z |
| Python 3.13, ubuntu-latest, newest NumPy | success | 2026-12-28T15:42:54Z |
| Python 3.13, windows-latest, newest NumPy | success | 2026-12-28T16:10:54Z |
| Python 3.14, ubuntu-latest, newest NumPy | success | 2026-12-28T15:41:46Z |
| Python 3.14, windows-latest, newest NumPy | success | 2026-12-28T16:03:42Z |
| Reproduce v0.5 on Linux (the manual job) | skipped | 2026-12-28T15:17:31Z |

Twelve jobs `success`, the manual job `skipped`: the condition of the approval is met.

## 2. Program

SHA-256 of `salt_draw_v08.py`: bb8356aec25ff2ca430cba244e4d34df8b579501c0240e99662afa3334f1129d, the value of the instructions and
the same file as in the rehearsal.

## 3. Freeze commit (read through the GitHub API, not yet in a clone)

* `main` is 744daae011d7645c86392ffe1bb7fa30f6dbcd4d.
* `prereg/v08/FREEZE_v0.8.json` in it: `core_sha256` cd9ff2591487dddf5bbddd60bb16d7cda2537f4ce83f043c1ddb15305fba1b70, `purpose`
  "TESARON v0.8 study run". Both agree with the instructions and the program.
* PREREG v0.8 §8 step 4: the digest is over the 64 characters of the salt, without a line end. The program does the same.

## 4. Open point: the UTC clock of this machine is three hours slow

| Server | Its Date header | UTC of this machine at the same moment |
|---|---|---|
| api.github.com | 16:38:43 | 13:38:51 |
| github.com | 16:38:48 | 13:38:51 to 13:38:52 |
| www.cloudflare.com | 16:38:52 | 13:38:52 |
| www.google.com | 16:38:53 | 13:38:52 to 13:38:53 |

The time zone is Turkey Standard Time (+03:00) and the Windows time service is stopped. The wall clock shows 16:38 where 19:38 is
right.

The program writes `remote_main_seen_utc` and `drawn_utc` from this clock. A draw now would record about 13:40Z. GitHub shows the run
of the freeze commit as created at 15:17:30Z and its last job as ended at 16:36:29Z. The record would thus say that the salt was drawn
before the freeze was public, against PREREG v0.8 §8 step 2, and it cannot be corrected afterwards. The program does not notice this:
it compares its clock only with the date of the freeze commit (2026-12-28T12:17:24Z), which is also about three hours before the push.

The draw waited for the designer's answer (option A: the author sets the clock right first; see 5).

## 5. After the clock was set right (by the author, in the Windows settings)

| Server | Its Date header | UTC of this machine at the same moment |
|---|---|---|
| api.github.com | 16:42:10 | 16:42:15 |
| github.com | 16:42:15 | 16:42:15 to 16:42:16 |
| www.cloudflare.com | 16:42:16 | 16:42:16 |
| www.google.com | 16:42:16 | 16:42:16 to 16:42:17 |
| www.microsoft.com | 16:42:17 | 16:42:17 |

The clock is right to within about a second (the answer of api.github.com was five seconds old).

Read again at 2026-12-28T16:42:17Z: run 52324154428, attempt 1, completed, `success`; twelve jobs `success`, one `skipped`; `main` is
744daae011d7645c86392ffe1bb7fa30f6dbcd4d.

At 2026-12-28T16:42:29Z:

* SHA-256 of the program: bb8356aec25ff2ca430cba244e4d34df8b579501c0240e99662afa3334f1129d.
* One fresh full clone in `scratch\clone`, no worktree, no mark of an earlier draw. HEAD and `origin/main` are the freeze commit, and it
  is the only commit that touches the manifest.
* `core_sha256` in `prereg/v08/FREEZE_v0.8.json`: cd9ff2591487dddf5bbddd60bb16d7cda2537f4ce83f043c1ddb15305fba1b70, the value of the
  instructions. `purpose`: "TESARON v0.8 study run".

The program is called once after this line was written.
