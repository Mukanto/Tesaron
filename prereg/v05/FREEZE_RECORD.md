# Freeze record: Tesaron v0.5

This record is outside the freeze manifest (PREREG v0.5 §9). It is appended to, never rewritten.

## Freeze (PREREG v0.5 §8, step 7)

| Item | Value |
|---|---|
| Date | 2026-11-29 (manifest written 2026-11-29T18:16:21Z; freeze commit 2026-11-29T21:16:30+03:00) |
| Pre-registration | `prereg/PREREG_v0.5.md`, draft 4, with `SPEC_v0.5.md` |
| Manifest | `prereg/v05/FREEZE_v0.5.json`, 225 files |
| Core hash | `431ea87a5524660e56b889dd386811394a273101e406143be7faf275484b202a` |
| Freeze commit | `60a988f45a967aaf164075455aba5adeabf7f8c0` (the only commit that touches the manifest) |
| Run machine | `platform.platform()`: `Windows-11-10.0.26300-SP0`; Python `3.14.2 (tags/v3.14.2:df79316, Dec  5 2025, 17:18:21) [MSC v.1944 64 bit (AMD64)]`; NumPy `2.4.1` |
| Gate | Truth_Gate v0.5.1 (kapi-oss `41967f5e6c325dd505c291104ba103d01c32300e`); one certificate, T-2 (`audit/v05/gate/t2.cert.json`), FALSIFIABLE with no flags, body `3ed29e9fe296b176444ff72bf21e84821b83ab7249d55267bba7970e914203eb`; `certify t2 --verify` exit 0 (the body reproduced); `audit/v05/gate/GATE_TOOL.json` with 171 file hashes; T-2 plus-world draws: 402 accepted, 0 skipped as undefined |
| Density study | `prereg/v05/DENSITY_STUDY.json` (m = 4) reproduced by the pre-freeze check from the tree to be frozen |
| Status lines | PREREG and SPEC_v0.5 line 3 replaced by the frozen lines of §8 step 6 before the manifest was written; line 4 of each is empty |
| Unit tests | First run on the tree with the frozen status lines and GATE_TOOL.json: 960 tests, 2 failures. Both were tests that asserted the draft state (`test_the_real_draft_files_are_refused_today` expected the real status lines to be refused; `test_the_tool_payload_and_writer` expected GATE_TOOL.json to be absent). A search for the same pattern found a third, which would have failed once the manifest existed (`test_the_real_repository_is_not_frozen_by_these_tests` expected the real manifest to be absent). The three were made state-independent, with their purpose kept: the real files carry the frozen status lines, and the tests leave the real GATE_TOOL.json and the real manifest as they found them. No code under `audit/` or `tesaron/` changed. A simulation in a scratch copy with a manifest written there: the three affected modules, 119 tests OK. Then the full suite on the tree to be frozen: 960 passed, 0 skipped, with git tests. |
| Pre-freeze check | `py -m audit.v05.runner.prefreeze_check` (all five checks: gate tool, tracked files and staged blobs, status lines, the density study reproduced, the v0.2 and v0.3 manifests): `PRE-FREEZE CHECK OK` |
| Manifest check | `py -m audit.v05.runner.freeze verify --coverage --require-readonly`: `FREEZE OK` |
| Clone verification | `py -m audit.v05.runner.clone_verify` on the freeze commit: v0.5, v0.3 and v0.2 manifests `FREEZE OK`, clone HEAD `60a988f45a967aaf164075455aba5adeabf7f8c0`, `CLONE VERIFIES`. The clone's files are writable (git does not keep read-only bits); the hashes all match. |
| Blind reviews | two (`prereg/v05/reviews/`): review 1, of draft 2 (1 blocking, 5 major, 12 minor), repaired in draft 3 with the author's decision 8; the targeted review 2, of draft 3 (16 of 18 repairs fixed, 2 partly; 0 blocking, 1 major, 8 minor), repaired in draft 4 (PREREG §10). Review 2 judged the draft ready to freeze once R2-1 was repaired. |
| No pilot | No correctness of a statement, band error, or T-2, arm, twin or benchmark outcome was read, printed or reported on any v0.5 world before the freeze (PREREG §2), with the exception disclosed there (R1-4: before draft 3, two end-to-end tests computed the Spearman correlation between learned degrees and true reliabilities on development worlds 930000 and 930001 and wrote it to temporary files that nobody opened). The stage-2 end-to-end tests run the test step on development worlds with a synthetic truth function and, since draft 3, a synthetic given support, so no outcome of the real truth is computed; their outputs go to temporary folders that the tests delete. The gate's worlds use synthetic correctness. No test world exists yet: their seeds need the salt. |
| Sign-off | The author, Hazar Şimşek, 2026-11-29: "Devam edelim" (in reply to "Dondurayım mı?"; the push waits for a separate approval) |
| Push | see "Push" below |

## Salt (PREREG v0.5 §8, step 8)

Not yet drawn. The salt is drawn by the Independent session only after the freeze commit is on the public repository.

## Push

Not yet pushed. The push needs the author's approval.

## Push (appended 2026-11-29)

- The author approved the push ("Push et", 2026-11-29). The ten v0.5 commits `f6fb78a` … `8c01d6b` (the plan, the
  spec and code, the density study, drafts 1–4, the gate certificate, the freeze commit `60a988f` and this record) were
  pushed to `https://github.com/Mukanto/Tesaron.git`, branch `main` (`c23e2bb..8c01d6b`). `git ls-remote` then showed
  `main` at `8c01d6b0e78a21f38a3bc49f7cf558df2cb4cb0f` (2026-11-29T18:18:37Z), of which the freeze commit is an
  ancestor.
- The salt was then requested from the Independent session (task `tesaron_v05_salt`), with the freeze commit
  `60a988f45a967aaf164075455aba5adeabf7f8c0` and the core hash
  `431ea87a5524660e56b889dd386811394a273101e406143be7faf275484b202a`.

## Salt drawn (appended 2026-11-29)

| Item | Value |
|---|---|
| Salt | `30d3295fea5583f49f0c677433926f490ac4472eb54fc188354e1bc3e196be14` |
| Drawn by | the Independent session itself (no subagent), task `tesaron_v05_salt`, with `python secrets.token_hex(32)` |
| Drawn at | 2026-11-29T18:19:50Z, after it read the public `main` with `git ls-remote` at 18:19:35Z (`8c01d6b…`) and confirmed in a shallow public clone (`--depth 5`, deleted before the draw) that the freeze commit is an ancestor of it (`merge-base --is-ancestor` exit 0; the freeze commit is its direct parent) |
| Given to it | the freeze commit `60a988f4…` and the core hash `431ea87a…`, copied exactly into its record |
| Its record | `E:\Independent\tasks\tesaron_v05_salt\SALT_RECORD.json`, read-only, SHA-256 `3646a0bf5e5f4ab8516167c0f2ce21657f1be5470762e9ae621140ef0162cd7d` (checked by the designer: the hash, the read-only flag and every field) |
| In the repository | `run/v05/SALT.json` |
