# Freeze record: Tesaron v0.8

This record is outside the freeze manifest and part of the freeze commit. Later one section is appended: the digests of the salt and of the plan, with the id of the freeze commit (PREREG v0.8 §8, step 4). What is written here is not changed afterwards.

## Freeze (PREREG v0.8 §8, step 1)

| Item | Value |
|---|---|
| Pre-registration | `prereg/PREREG_v0.8.md`, SHA-256 `6cb35cdcd3ff3489056570dd9ce43c8c37a00c3566380da6b55b8e4c5713fc8e` |
| Estimators | `prereg/v08/ESTIMATORS.md`, SHA-256 `39477a042feeec0ff946159e7728ccd2d729c72698a463b6788fd480866d9501` |
| World specification | `prereg/v07/WORLD_SPEC.md`, SHA-256 `cf9903791332a78b7b63a5baa59f218924419847e5b40f17898d9500b0a2b9c3`, unchanged since v0.7 |
| Manifest | `prereg/v08/FREEZE_v0.8.json`, 63 files of `v08/`, 29 of `v07/`, 246 modules of `audit/` and `tesaron/`, SHA-256 `ce9fdc163261504a929cd3926cee7a709634c92ab8934f3e64dac7dbaca6f210` |
| Core hash | `cd9ff2591487dddf5bbddd60bb16d7cda2537f4ce83f043c1ddb15305fba1b70` |
| Gate | passed on 2026-12-28, [`evidence/GATE.md`](evidence/GATE.md). The 14 files of `v08/` that it loaded are unchanged. After it, `claims/texts.json` received the approved wording and one docstring was corrected |
| Environment of the run | Windows 11, Python 3.14.2, NumPy 2.4.1 |
| Approval of the author, Hazar Şimşek | "Taslak 2'yi, sıkı onarım kuralını ve dört cümleyi onaylıyorum; testler temizse dondurma, commit ve push'la devam et" (2026-12-28) |

A commit cannot hold its own id; the id comes with the section on the digests.

## Checks before the freeze

| Check | Result |
|---|---|
| Tests of `v08/` with the slow ones, Windows | 262 tests, OK; fresh clone, on another drive than the working copy |
| Tests of `v08/` with the slow ones, Ubuntu 24.04 | 262 tests, OK, with `TESARON_FROZEN` unset and set; the same tree |
| Tests of `v07/`, Windows | 571 tests, 13 skipped (large variants), OK; fresh clone |
| Tests of the repository, Windows | 3,138 tests in 134 modules ran, 6 skipped. One module failed in the copies of the parallel run: it checks the v0.6 manifest, whose sealed files are empty in those copies. It passed afterwards in a fresh clone |
| `freeze.py verify` | verified in a fresh clone on Windows and, for a copy with the same code, on Ubuntu; the manifest also checked by a separate program |
| Freeze manifests of v0.2, v0.3, v0.5 and v0.6 | `FREEZE OK` for all four; the code of v0.7 is that of its manifest |
| Rehearsal of the whole run with the final code, invented core and salt and worlds of equally reliable sources, 1,000 pairs, then repeated | the same byte for byte; about 16 minutes each with seven and eight processes; both claims failed, as they must there |
| The instruction for repeating the run, from another copy, on Windows and Ubuntu | the same `PLAN.json` for an invented salt, the same records for seven rehearsal pairs |
| Rehearsal of the draw of the salt by the Independent session, with a made-up repository | as expected; a second call was refused |
| Worlds of the name space `study` | none but those of the two excluded development seeds |

## Digests of the salt and of the plan (addendum)

| Item | Value |
|---|---|
| Freeze commit | `744daae011d7645c86392ffe1bb7fa30f6dbcd4d`, public on 2026-12-28; all twelve jobs of the public tests ended green (GitHub run 52324154428; the manual job for v0.5 is skipped as always) |
| SHA-256 of the salt, taken over its 64 hexadecimal characters as ASCII, without a line end | `425fc945ec25860c37afc442658a9c08ddfddcff7d633bea6039479341840ee2` |

The Independent session drew the salt once, after the public tests had ended and after it had read their result itself (step 2). The designer has received only this digest so far. The digest of `PLAN.json` follows here in a commit of its own, before the first pair is computed.

**The time on the freeze commit is three hours early.** The clock of the machine was three hours slow from its start on that day. The commit carries 12:17:24 UTC; GitHub shows the run of its public tests as created at 15:17:30 UTC and its last job as ended at 16:36:29 UTC. The Independent session noticed this before the draw. The author then set the clock right, it was compared with several servers, and only after that the salt was drawn. The commit itself stays as it is.

| Item | Value |
|---|---|
| Commit that published the digest of the salt | `15b74b51c7aacab83e4058bef6ec0fad7774936a` |
| SHA-256 of `PLAN.json` | `7aa48276c50e2dab4ebfcebdd294e9773121b07371e8aaf30ee0f3141156f0f4` |

After that commit the Independent session compared the public digest with its salt and released the record to the designer. `run_study.py prepare` then made `PLAN.json`: the salt, the 1,000 pair seeds and the hashes of the code. No pair has been computed at the time of this commit. The salt itself is published with the results.
