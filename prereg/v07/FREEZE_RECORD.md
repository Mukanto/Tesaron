# Freeze record: Tesaron v0.7

This record is outside the freeze manifest and part of the freeze commit. Later one section is appended: the digests of the salt and of the plan, with the id of the freeze commit (PREREG v0.7 §8, step 4). What is written here is not changed afterwards.

## Freeze (PREREG v0.7 §8, step 1)

| Item | Value |
|---|---|
| Pre-registration | `prereg/PREREG_v0.7.md`, SHA-256 `2ea430bef8de73d7d4a777f7bfc63600c80ea79bd1e740ef8f08d65e625e67a6` |
| World specification | `prereg/v07/WORLD_SPEC.md`, SHA-256 `cf9903791332a78b7b63a5baa59f218924419847e5b40f17898d9500b0a2b9c3` |
| Manifest | `prereg/v07/FREEZE_v0.7.json`, 29 files of `v07/`, 246 modules of `audit/` and `tesaron/`, SHA-256 `ba55435ca2eccbc95abd7958f72e9d26fe5e97a61b8a9d3f32fa39b5eef128ab` |
| Core hash | `2b37ff4bb061d3680c37088b5664c287be67f3fa19b85c521a6da4e7c7a9ec51` |
| Gate | passed on 2026-12-27, [`evidence/GATE.md`](evidence/GATE.md). Every file it loaded is unchanged. `evaluation/study.py` and `evaluation/tables.py`, which it does not load, were repaired after it, and `evaluation/texts.json`, which it does not read, received the approved wording |
| Environment of the run | Windows 11, Python 3.14.2, NumPy 2.4.1 |
| Approval of the author, Hazar Şimşek | "Son metni onaylıyorum; testler temizse dondurma, commit ve push'u zincir olarak onaylıyorum" (2026-12-27) |

A commit cannot hold its own id; the id comes with the section on the digests.

## Checks before the freeze

| Check | Result |
|---|---|
| Tests of `v07/`, Windows | 571 tests, 13 skipped (large variants), OK; fresh clone |
| Tests of `v07/`, Ubuntu 24.04 | 571 tests, the same 13 skipped, OK; the same tree |
| Tests of the repository, Windows | 3,138 tests in 134 modules ran, 6 skipped. Two modules failed in the copies of the parallel run: one named a file with Windows line ends, which was then repaired; the other checks the v0.6 manifest, whose sealed files are empty in those copies. Both passed afterwards in a fresh clone of the final tree |
| `araclar/dondur.py dogrula` | verified, on Windows and on Ubuntu; the manifest also checked by a separate program |
| Freeze manifests of v0.2, v0.3, v0.5 and v0.6 | `FREEZE OK` for all four |
| Rehearsal of the whole run with the final code, invented seeds and worlds of equally reliable sources, 1,000 pairs, then repeated | the same byte for byte |
| World of the name space `study` | none but those of the two excluded development seeds, for which nothing was learned or evaluated |

## Digests of the salt and of the plan (addendum)

| Item | Value |
|---|---|
| Freeze commit | `0d02cbd90889276618511b00526cf147f4ba1bd5`, public on 2026-12-27; all ten jobs of the public tests ended green (GitHub run 52126451017; the manual job for v0.5 is skipped as always) |
| SHA-256 of the salt, taken over its 64 hexadecimal characters as ASCII, without a line end | `06098a5f6d746743cb6fbc64e1f987129aa758fd63dac0fc78067b331497d2f5` |

The Independent session drew the salt once, after the public tests had ended and after it had read their result itself (step 2). The designer has received only this digest so far. The digest of `PLAN.json` follows here in a commit of its own, before the first pair is computed (step 4).

| Item | Value |
|---|---|
| Commit that published the digest of the salt | `b72e5e18da5c5c7d741bad7e0f3971578038478c` |
| SHA-256 of `PLAN.json` | `f1a76a10e46e9601ee60398631606f677fa53d5977ed30a36cc4875e6762eda4` |

After that commit the Independent session compared the public digest with its salt and released the record to the designer. `araclar/kosu.py hazirla` then made `PLAN.json`: the salt, the 1,000 pair seeds and the hashes of the code. No pair has been computed at the time of this commit. The salt itself is published with the results.
