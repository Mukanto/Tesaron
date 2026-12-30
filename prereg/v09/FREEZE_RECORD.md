# Freeze record: Tesaron v0.9

This record is outside the freeze manifest and part of the freeze commit. Later one section is appended: the digests of the salt and of the plan, with the id of the freeze commit (PREREG v0.9 §8, step 4). What is written here is not changed afterwards.

## Freeze (PREREG v0.9 §8, step 1)

| Item | Value |
|---|---|
| Pre-registration | `prereg/PREREG_v0.9.md`, SHA-256 `2b0dc825040a5a0fb2b96e6f731411d2c4039f703a12ab9262ad25f0f5ead3fe` |
| Estimator of the claim | `prereg/v09/ESTIMATOR_S16F.md`, SHA-256 `e4af40f7e0fa37647ea8948d657dcac5d5c6ffbc554ff5d6df1598dfb9480ee8` |
| Other estimators | `prereg/v09/ESTIMATORS.md`, SHA-256 `5eac40b79aa2b628bf7916a073d94ac3793ee459c22afad9a68ae62b4e17e396`; `prereg/v08/ESTIMATORS.md`, unchanged since v0.8 |
| Worlds | `prereg/v09/WORLD_SUPPLEMENT.md`, SHA-256 `84fbd8e0b1531a535fff368474eaae6afefd100504790e4cfad1a9a60901fe68`; `prereg/v07/WORLD_SPEC.md`, unchanged since v0.7 |
| Manifest | `prereg/v09/FREEZE_v0.9.json`: 129 files of `v09/`, 11 of `v08/`, 28 of `v07/`, 246 modules of `audit/` and `tesaron/`, 7 documents; SHA-256 `9a4469abcf4b3a088dbdc6b93f34cd3cfbb091d184a0e9aea76b06821187ae01` |
| Core hash | `241647491d1e12d4f1fffd87372818f2be496b9ab07f6255f9173a055c142ce0` |
| Gate | passed on 2026-12-29, [`evidence/GATE.md`](evidence/GATE.md), [`evidence/GATE_notes.md`](evidence/GATE_notes.md). All files that it loaded are unchanged; the manifest is refused otherwise |
| Environment of the run | Windows 11, Python 3.14.2, NumPy 2.4.1 |
| Approval of the author, Hazar Şimşek | "Taslak 5'i onaylıyorum; testler temizse dondurma, commit ve push'u zincir olarak uygula" (2026-12-29) |

A commit cannot hold its own id; the id comes with the section on the digests.

**After this approval** two sentences of the pre-registration (status line and §2, item 12) received the exception "except from the two excluded development seeds", because the path of the run was then tried on them. No value of these two pairs was shown.

## Checks before the freeze

| Check | Result |
|---|---|
| Tests of `v09/` with the slow ones, Windows | 478 tests in 34 modules, OK; another copy of the repository, on another drive |
| Tests of `v09/` with the slow ones, Ubuntu 24.04 | 478 tests, OK, with `TESARON_FROZEN` unset and set; the same tree |
| Tests of `v08/` with the slow ones, Windows | 262 tests, OK. A first run beside the tests of `v07/` in the same clone had one failure: the test that no file of the repository changes saw the temporary files of the other tests. Alone it passed |
| Tests of `v07/`, Windows | 571 tests, 13 skipped (large variants), OK |
| Tests of the repository, Windows | 3,138 tests in 134 modules ran, 6 skipped. One module failed in the copies of the parallel run: it checks the v0.6 manifest, whose sealed files are empty in those copies. It passed afterwards in the clone with all files |
| `freeze.py verify` | verified on Windows and on Ubuntu, in other copies; the manifest also checked by a separate program |
| Freeze manifests of v0.2, v0.3, v0.5, v0.6, v0.7 and v0.8 | verified; no listed file has changed |
| All 1,000 pairs of the selection run again with the final code, both ways | 430,000 values, no difference |
| Path of the study on the two excluded development seeds, no value shown | both generators, learning apart, both ways and the check of the record agree |
| Rehearsal of the whole run with the final code, invented core and salt and worlds of equally reliable sources, 1,000 pairs | complete, about 2 h 20 min with five to seven processes; the claim failed, as it must there. For the trial of `repeat` 48 pairs were computed afresh and the other records copied: records and result files the same byte for byte |
| The instruction for repeating the run, from another copy, on Windows and Ubuntu | the same `PLAN.json` for an invented salt, the same records for seven rehearsal pairs, byte for byte |
| Worlds of the name space `study` | none but those of the two excluded development seeds |

## Digests of the salt and of the plan (addendum)

| Item | Value |
|---|---|
| Freeze commit | `962b74ae9c7fc4ed68ada62114bb7b0a7c9a5819`, public on 2026-12-29; all fourteen jobs of the public tests ended green (GitHub run 52538047870; the manual job for v0.5 is skipped as always) |
| SHA-256 of the salt, taken over its 64 hexadecimal characters as ASCII, without a line end | `ed53f750d5dc2c027ec845b718af6ba676150887082209962023a3c365251e23` |

The Independent session drew the salt once, after the public tests had ended and after it had read their result itself (step 2). The designer has received only this digest so far. The digest of `PLAN.json` follows here in a commit of its own, before the first pair is computed. The clock of the computer was compared with public servers before the draw; it was right to within a few seconds.

| Item | Value |
|---|---|
| Commit that published the digest of the salt | `8f13fd1b4a7be321aef6f636f2fdf912c148c300` |
| SHA-256 of `PLAN.json` | `1fdfd35835ff9a2339487f6374afd8c108d34c4a052bf43f8270be7e8fe44e0f` |

After that commit the Independent session compared the public digest with its salt and released the record to the designer. `run_study.py prepare` then made `PLAN.json`: the salt, the 1,000 pair seeds and the hashes of the code. No pair has been computed at the time of this commit. The salt itself is published with the results.
