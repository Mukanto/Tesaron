# Rehearsal of the draw of the salt of Tesaron v0.9

Everything here is made up. Done by the Independent session itself on 2026-12-30, 01:30Z, without a subagent. The salt is not stated.

**Result: as expected.** First call exit status 0, second call exit status 3 and no new file. No error in the program that stands
against the real draw.

## 1. Program
* SHA-256 of `salt_draw_v09.py`: 90874fd85a70beaa1a157a791bc76217f92be5fecaaa50847140ba0e4afb94f7, the value of the instructions.
* Read completely and compared with `salt_draw_v08.py` of the real draw (bb8356ae…f1129d). The code differs in three places only: the
  path of the manifest (`prereg/v09/FREEZE_v0.9.json`), the purpose (`TESARON v0.9 study run`) and the name of the mark
  (`tesaron-v09-salt-…`). The other differences are "v0.8" to "v0.9" in the help texts.

## 2. Calls

| Call | Exit status | What happened |
|---|---|---|
| first, `--out out\SALT_RECORD.json` | 0 | one line: `salt digest c78b87bd81a053d6e5dfb984421d7080fe397133b865ba9d1ad923fc6063a1b4`; record and hash file written, both read-only; mark in the clone |
| second, same clone, `--out out\SECOND.json` | 3 | "refusing, nothing was drawn: FileExistsError …" on the mark; neither `SECOND.json` nor its hash file remains; the first record is unchanged |

Tried in addition, without a draw: `--read` on the record (0, the same digest), `--read` on a made-up unfinished record (3, see
finding 1), an incomplete command line (2).

## 3. Digest
Computed from the record with two tools of my own (`scratch\own_digest.py`; sed with sha256sum), neither of which prints the salt: both
give the digest above. The hash file agrees with the record, the record has LF only, and the times are in order.

## 4. Findings
None of them needs a change of the program before the draw.

1. **`--read` words a lost draw wrongly (low).** On a record that still holds the mark UNFINISHED DRAW, `--read` answers "refusing,
   nothing was drawn: no whole record" with exit status 3. After a stop between the draw and the write this would be false: the salt may
   have been drawn. Exit 3 means "nothing was drawn" only for a call that draws, never for `--read`. A sentence in the instructions of
   the real draw is enough.
2. **A second draw is prevented by procedure, not by the program (known since v0.7).** The mark lies in the git folder of one clone. A
   second clone or a linked worktree would allow another draw. The rule "one fresh clone, one call" covers it.
3. **The program trusts the clock of the machine (known since the v0.8 draw).** It compares the clock only with the date of the freeze
   commit, which comes from the same machine. A clock that is slow at both times passes. The clock should be measured against public
   servers before the call. It is right now (Cloudflare and Google, to the second, 01:30:07Z).
4. **Ways in which the salt could come out:** it is not printed, not an argument and not in an error text. It stands in clear text in
   `out\SALT_RECORD.json`, which any program of the same Windows account can read. That the designer does not open the folder before the
   release is a rule, not a barrier.
5. **Exit status 1 (known):** the text "THE SALT WAS DRAWN AND ITS RECORD IS NOT WHOLE" ends with 1, which the header of the program does
   not list. The instructions of v0.8 covered it ("anything else, also 1").

## 5. Not checked
* PREREG v0.9, the real manifest and the code that will use the salt were not in the folder. The path of the manifest, the purpose text
  and the digest rule of §8 step 4 are therefore not compared with them. A wrong path or purpose would lead to a refusal, not to a draw.
* Exit status 4 and the other refusals were read, not run.
