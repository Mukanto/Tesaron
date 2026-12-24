# Freeze record: Tesaron v0.6

This record is outside the freeze manifest (PREREG v0.6 §9) and part of the freeze commit. One section is added to it later, once: the
digest of the salt, with the id and the date of the freeze commit (§8 step 10). Everything else about the run stands in the post-run audit.

## Freeze (PREREG v0.6 §8, steps 8 and 9)

| Item | Value |
|---|---|
| Pre-registration | `prereg/PREREG_v0.6.md`, SHA-256 `d6b0cdb9aa5321e99e2d8701ae8779bdedbcb3148631c0f129815474b8b1514f` |
| Manifest | `prereg/v06/FREEZE_v0.6.json`, 432 files |
| Core hash | `534d49f5c6b3bcb7de056fcf08b6036a181ff2dd956182a4263c8bff3855eea6` |
| Run machine | `Windows-11-10.0.26300-SP0`, Python `3.14.2` |
| Gate | `audit/v06/gate/h1.cert.json`, FALSIFIABLE with no flags, body SHA-256 `c60aa3274c770b3d7b87d7b7aba7916ca43535d63ed6a714c1b610f9a79b898f`; Truth_Gate v0.5.1 |
| Evidence outside the repository | `prereg/v06/reviews/EVIDENCE_v0.6.md` |
| Approval of the author, Hazar Şimşek | "Düzeltmeyi, dondurmayı ve testler temizse push'u zincir olarak onaylıyorum" (2026-12-24) |

A commit cannot hold its own id; the id comes, with the date of the commit, in the section on the digest of the salt.

## Checks before the freeze (§8 step 8)

| Check | Command | Exit status | Last line |
|---|---|---|---|
| Certificate | `python -B -s -m audit.v06.gate.certify h1 --verify` | 0 | `wrote E:\Claude Projects\Tesaron\audit\v06\gate\GATE_TOOL.json` |
| Tests | `python -B par_full.py: python -B -m unittest discover -s tests -p MODULE.py for each module, final text, Windows` | 0 | `134 modules, 3138 of 3138 tests ran, 6 skipped, 0 modules not ok` |
| Forms and freeze path | `python -B -m unittest tests.test_v06_freeze_path; python -B prova.py for its four parts` | 0 | `OK, then four times BAD: []` |
| Public refs | `python -B genel_ref.py, remote_snapshot from a fresh clone` | 0 | `10 public refs, every one resolves to a commit; main fb03d7bd59da2c3393a6c8c19fd7e03bbc4f001b` |
| Pre-freeze check | `python -B -m audit.v06.prefreeze_check` | 0 | `PRE-FREEZE CHECK OK` |


## Salt drawn (addendum)

| Item | Value |
|---|---|
| Salt digest (SHA-256 of the decoded 32 bytes) | `5cfa967cd6d57d6c890cb1961667917d32ee779ef377f0f9069be739ee8a3263` |
| Freeze commit | `48e0037a58a9733eaaa35303c35733f668d4857f` |
| Freeze commit date | `2026-12-24T18:31:12+03:00` |
