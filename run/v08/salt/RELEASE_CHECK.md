# tesaron_v08_salt: check before the release of the record

Read by the Independent session itself from the public repository https://github.com/Mukanto/Tesaron at 2026-12-28T16:43:44Z, with
`git ls-remote` and the GitHub API.

* `main` is 15b74b51c7aacab83e4058bef6ec0fad7774936a. Its only parent is the freeze commit 744daae011d7645c86392ffe1bb7fa30f6dbcd4d, so
  `main` holds the freeze commit. The one change is `prereg/v08/FREEZE_RECORD.md`, 11 lines added, none removed.
* The repository is public.
* Digest in the section "## Digests of the salt and of the plan (addendum)" of `prereg/v08/FREEZE_RECORD.md`:
  425fc945ec25860c37afc442658a9c08ddfddcff7d633bea6039479341840ee2
* Digest computed here from the salt in `out\SALT_RECORD.json` (SHA-256 of the 64 characters, ASCII, no line end), not taken
  from the output of the program:
  425fc945ec25860c37afc442658a9c08ddfddcff7d633bea6039479341840ee2

The two are equal. The copy of the record is put at `out\release\SALT_RECORD.json` after this file was written.
