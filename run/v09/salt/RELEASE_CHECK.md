# tesaron_v09_salt: check before the release of the record

Read by the Independent session itself from the public repository https://github.com/Mukanto/Tesaron at 2026-12-30T01:32:55Z, with
`git ls-remote` and the GitHub API.

* `main` is 8f13fd1b4a7be321aef6f636f2fdf912c148c300. Its only parent is the freeze commit 962b74ae9c7fc4ed68ada62114bb7b0a7c9a5819, so
  `main` holds the freeze commit. The one change is `prereg/v09/FREEZE_RECORD.md`, 9 lines added, none removed.
* The repository is public.
* Digest in the section "## Digests of the salt and of the plan (addendum)" of `prereg/v09/FREEZE_RECORD.md`:
  ed53f750d5dc2c027ec845b718af6ba676150887082209962023a3c365251e23
* Digest computed here from the salt in `out\SALT_RECORD.json` (SHA-256 of the 64 characters, ASCII, no line end), not taken
  from the output of the program:
  ed53f750d5dc2c027ec845b718af6ba676150887082209962023a3c365251e23

The two are equal. The copy of the record is put at `out\release\SALT_RECORD.json` after this file was written.
